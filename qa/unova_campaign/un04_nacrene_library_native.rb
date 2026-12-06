module BlueUnovaNacreneLibraryQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaNacreneLibrary

  def self.act(step)
    point=EVENT::POINTS.fetch(step)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    id=EVENT::STEPS.index(step)+1
    QA.require!($game_map.events.fetch(id).starting,"interaction not started: "+step.to_s)
    it=QA.start_interpreter(id)
    deadline=System.uptime+100
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"event unexpectedly transferred or timed out")
      Graphics.update if it.running?
    end
  end

  def self.passable?(map)
    [2,4,6,8].any? { |d| map.passableStrict?(15,11,d) }
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-library-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-library-regions.rb",Dir.pwd)
    Game_Map.prepend(EVENT::MapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4036) && ![4035,4037,4040,4044,4048].any? { |n| infos.key?(n) },
                "wrong isolated gym fixture")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4036,15,26]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    EVENT::TRAINERS.each_value do |name,type|
      GameData::TrainerType.register({id:type,real_name:name,gender:(name=="Carter" ? 0 : 1),base_money:0,skill_level:32})
    end
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "library battle timed out" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_library_results=[]
    $blue_library_clues=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        match=BlueUnovaNacreneLibrary::TRAINERS.find { |_,(name,type)| foe.name==name && foe.trainer_type==type }
        raise "unexpected native trainer" unless match
        step=match.first
        mons=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        raise "wrong BW1 library roster" unless mons==BlueUnovaNacreneContract::LIBRARY_TRAINERS.fetch(step) &&
          foe.party.all? { |m| m.item_id.nil? }
        decision=super
        $blue_library_results << [step,decision]
        decision
      end
    end)
    def BlueUnovaNacreneLibrary.pbMessage(line); $blue_library_clues << line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO"),"could not initialize Trilogy control")
    records=state.fetch("field_events")
    prerequisites=[EVENT::N_DONE,EVENT::HAWES]
    records["UNOVA"]=[EVENT::N_DONE]
    strong=-> do
      mon=Pokemon.new(:SNIVY,95)
      mon.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
      mon
    end
    $player.party.replace([strong.call])
    act(:carter_win)
    QA.require!($blue_library_results.empty? && !passable?($game_map),"library ran before Hawes")
    records["UNOVA"]=prerequisites.dup
    state["current"]="KANTO"
    act(:carter_win)
    state["current"]="UNOVA"
    act(:tepig_book)
    QA.require!($blue_library_results.empty? && $blue_library_clues.empty? && !passable?($game_map),
      "out-of-region or out-of-order action ran")
    base_layer=->(map) { (0...28).flat_map { |y| (0...30).map { |x| EVENT.table(map)[x,y,1] } } }
    before=base_layer.call($game_map)
    EVENT::STEPS.each_with_index do |step,i|
      if step==:lydia_win
        weak=Pokemon.new(:MAGIKARP,2)
        weak.moves.replace([Pokemon::Move.new(:SPLASH)])
        weak.hp=1
        $player.party.replace([weak])
        act(step)
        QA.require!($blue_library_results.last==[:lydia_win,2] && !records["UNOVA"].include?(EVENT.flag(step)) &&
          !passable?($game_map),"Lydia defeat advanced the puzzle")
        $player.party.replace([strong.call])
      end
      act(step)
      expected=prerequisites+EVENT::STEPS.first(i+1).map { |name| EVENT.flag(name) }
      QA.require!(records["UNOVA"]==expected,"wrong progress after "+step.to_s)
      QA.require!(!passable?($game_map),"shelf opened early") unless step==:tepig_book
    end
    QA.require!($blue_library_results==[[:carter_win,1],[:satomi_win,1],[:lydia_win,2],[:lydia_win,1]] &&
      $blue_library_clues.size==5 && passable?($game_map),"missing native battles or final shelf")
    after=base_layer.call($game_map)
    changes=before.each_index.select { |i| before[i]!=after[i] }
    QA.require!(changes==[11*30+15],"library changed more than one tile")
    QA.path_to([15,6]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4036,15,6],"couldn't reach Lenora's marker")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    copy=Game_Map.new
    copy.setup(4036)
    QA.require!(passable?(copy),"library shelf reset after map setup")
    act(:tepig_book)
    QA.require!($blue_library_clues.size==5 && Dir.empty?(saves) &&
      $blue_library_results.size==4,"replay repeated an event or created a save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n4:5:3:1:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNacreneLibraryNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNacreneLibraryNoModal)
  PluginManager.runPlugins
  BlueUnovaNacreneLibraryQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
