module BlueUnovaCasteliaHarlequinsQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaCasteliaSwitches
  def self.press(index,side)
    plate=EVENT.plate(index,side)
    id=2*index+(side==:left ? 1 : 2)
    QA.start_door({"source"=>4011,"event"=>id,"threshold"=>plate})
    it=QA.start_interpreter(id)
    deadline=System.uptime+110
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"plate transferred or timed out")
      Graphics.update if it.running?
    end
    # Make it possible to walk on the same touch plate a second time.
    QA.step(2)
  end

  FOES=BlueUnovaCasteliaHarlequins
  def self.visible(role,id)
    QA.path_to(FOES::VISIBLE.fetch(role)).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"visible trainer action missing")
    it=QA.start_interpreter(id)
    deadline=System.uptime+90
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"visible trainer timeout")
      Graphics.update if it.running?
    end
  end

  def self.gates(map)
    EVENT::ROWS.each_with_index.filter_map do |y,i|
      i if [2,4,6,8].any? { |d| map.passableStrict?(15,y,d) }
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-castelia-gym-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-castelia-gym-regions.rb",Dir.pwd)
    Game_Map.prepend(EVENT::MapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4011) && ![4010,4035,4040,4044,4065].any? { |n| infos.key?(n) },
      "wrong gym scratch index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4011,15,46]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"couldn't seed Basic")
    events=state.fetch("field_events")
    events["UNOVA"]=[EVENT::RESCUED]
    GameData::TrainerType.register({id:FOES::TYPE,real_name:"Arlequim QA",gender:0,base_money:0,skill_level:32})
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Castelia trainer timed out" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_harlequin_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        key=foe.name.downcase.to_sym
        actual=foe.party.map { |mon| [mon.species,mon.level,mon.ability_id,mon.moves.map(&:id)] }
        raise "wrong BW1 gym trainer" unless actual==BlueUnovaCasteliaContract::HARLEQUINS.fetch(key) &&
          foe.party.all? { |mon| mon.item_id.nil? && mon.gender==0 }
        decision=super
        $blue_harlequin_results << [key,decision]
        decision
      end
    end)
    strong=-> do
      mon=Pokemon.new(:SNIVY,95)
      mon.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
      mon
    end
    $player.party.replace([strong.call])
    visible(:jack,13)
    visible(:jack,13)
    QA.require!($blue_harlequin_results==[[:jack,1]],"Jack didn't battle exactly once")
    EVENT::ROWS.each_with_index do |_,i|
      visible(:kerry,14) if i==1
      press(i,:left)
      QA.require!(gates($game_map)==(0...i).to_a,"left switch unlocked a gate early")
      if i==2
        weak=Pokemon.new(:MAGIKARP,2)
        weak.moves.replace([Pokemon::Move.new(:SPLASH)])
        weak.hp=1
        $player.party.replace([weak])
        press(i,:right)
        QA.require!($blue_harlequin_results.last==[:rick,2] && gates($game_map)==[0,1] &&
          !events["UNOVA"].include?(EVENT.flag(i,:right)) &&
          !events["UNOVA"].include?(FOES.flag(:rick)),"Rick loss advanced a switch or flag")
        $player.party.replace([strong.call])
      end
      press(i,:right)
      QA.require!(gates($game_map)==(0..i).to_a,"gate failed after the second switch")
    end
    expected=[[:jack,1],[:kerry,1],[:rick,2],[:rick,1],[:louis,1]]
    QA.require!($blue_harlequin_results==expected && %i[jack kerry rick louis].all? { |role|
      events["UNOVA"].include?(FOES.flag(role))
    },"wrong trainer progression")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    press(4,:left)
    QA.path_to([15,4]).each { |d| QA.step(d) }
    QA.require!($blue_harlequin_results==expected && gates($game_map)==(0...6).to_a &&
      QA.position==[4011,15,4] && $game_map.events.size==14 && Dir.empty?(saves),"gym replay or route failed")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1:1:2:1:1:6")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaCasteliaHarlequinsNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaCasteliaHarlequinsNoModal)
  PluginManager.runPlugins
  BlueUnovaCasteliaHarlequinsQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
