module BlueUnovaUN04ArcBQA
  QA=BlueMapIDComposedQA
  DOORS=[
    [4037,2,[15,0],4036,[15,26]], [4036,9,[15,27],4037,[15,1]],
    [4037,1,[15,21],4035,[20,9]], [4035,3,[0,17],4044,[46,29]],
    [4044,1,[47,29],4035,[1,17]], [4035,1,[20,8],4037,[15,20]]
  ].map { |row| %w[source event threshold destination arrival].zip(row).to_h.freeze }.freeze

  def self.act(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"Arc B actor missing")
    it=QA.start_interpreter(id)
    deadline=System.uptime+100
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Arc B scene timed out")
      Graphics.update if it.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-arc-b-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-arc-b-regions.rb",Dir.pwd)
    Game_Map.prepend(BlueUnovaNacreneLibrary::MapHook)
    Game_Map.prepend(BlueUnovaNacreneTheft::ScratchMapHook)
    Game_Map.prepend(BlueUnovaPinwheelGate::ScratchMapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==211 && [4035,4036,4037,4044].all? { |n| infos.key?(n) } &&
      ![4010,4040,4048,4065,4076].any? { |n| infos.key?(n) },"wrong Arc B index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4037,15,20]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    [*BlueUnovaNacreneLibrary::TRAINERS.values.map(&:last),BlueUnovaNacreneLenora::TYPE,
      BlueUnovaPinwheelGrunts::TYPE].each do |id|
      GameData::TrainerType.register({id:id,real_name:"Unova QA",gender:0,base_money:0,skill_level:32})
    end
    GameData::Item.register({id: :UNOVA_QA_DRAGON_SKULL,real_name:"Caveira de Dragão (QA)",pocket:8,price:0,
                            flags:["KeyItem"],consumable:false,real_description:"Peça do museu de Nacrene."})
    GameData::Item.register({id: :UNOVA_QA_TM_RETALIATE,real_name:"TM de Unova - Retaliate",pocket:9,price:0,
      field_use:3,move: :RETALIATE,consumable:false,real_description:"TM regional de QA."})
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Arc B battle did not finish" if @rounds>30
        0
      end
      def pbFightMenu(*); raise "moves refused" unless yield(0) || yield(1); end
      def pbChooseTarget(idx,*); @battle.allOtherSideBattlers(idx).first&.index || -1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_arc_b_battles=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.first
        tag=foe.name=="Recruta Plasma" ? "Grunt #{foe.id-43110}" : foe.name
        decision=super
        $blue_arc_b_battles<<[tag,decision]
        decision
      end
    end)
    [BlueUnovaNacreneLibrary,BlueUnovaNacreneLenora,BlueUnovaNacreneTheft,BlueUnovaPinwheelSkull].each do |m|
      m.define_singleton_method(:pbMessage) { |*| }
    end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO"),"could not seed Trio")
    prior=[BlueUnovaNacreneHawes::N_DONE,BlueUnovaNacreneHawes::DONE]
    records=state.fetch("field_events")
    records["UNOVA"]=prior.dup
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:FLAMETHROWER),Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    bag=%i[MOONSTONE UNOVA_QA_TM_RETALIATE].to_h { |i| [i,$bag.quantity(i)] }
    crystals=BlueRegions.crystal_total(state,0)
    walked=[QA.cross(scene,DOORS[0])]
    BlueUnovaNacreneLibrary::STEPS.each_with_index { |step,i| act(i+1,BlueUnovaNacreneLibrary::POINTS.fetch(step)) }
    act(10,[15,6])
    QA.require!(BlueRegions.local_achievements(state,"UNOVA").count("BASIC")==1 &&
      BlueRegions.crystal_total(state,0)==crystals+1 && $bag.quantity(:UNOVA_QA_TM_RETALIATE)==bag[:UNOVA_QA_TM_RETALIATE]+1,
      "Lenora or its reward absent")
    walked<<QA.cross(scene,DOORS[1])
    act(3,[15,15])
    walked<<QA.cross(scene,DOORS[2])
    act(2,[23,9])
    walked<<QA.cross(scene,DOORS[3])
    BlueUnovaPinwheelGrunts::POS.each_with_index { |pt,i| act(i+2,pt) }
    act(5,[9,7])
    act(6,[10,8])
    act(7,[12,8])
    expected=["Carter","Satomi","Lydia","Lenora","Grunt 0","Grunt 1","Grunt 2","Grunt 3"].map { |name| [name,1] }
    QA.require!($blue_arc_b_battles==expected && $bag.quantity(:UNOVA_QA_DRAGON_SKULL)==0 &&
      $bag.quantity(:MOONSTONE)==bag[:MOONSTONE]+1 && records["UNOVA"].size==prior.size+19 &&
      records["UNOVA"].last==BlueUnovaPinwheelSkull::RETURNED && $player.party==[strong],
      "Arc B battle/progress/item mismatch")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    act(7,[12,8])
    walked<<QA.cross(scene,DOORS[4])
    walked<<QA.cross(scene,DOORS[5])
    QA.require!(walked.size==6 && QA.position==[4037,15,20] &&
      $game_map.events.fetch(4).instance_variable_get(:@erased)==true && $blue_arc_b_battles==expected &&
      bag.all? { |i,quantity| $bag.quantity(i)==quantity+1 },"Arc B rollback or exhibit replay")
    files=Dir.children(saves)
    QA.require!(files.size<=1 && files.all? { |filename|
      file=File.join(saves,filename)
      filename.match?(/\.rxdata\z/i) && File.file?(file) && File.dirname(File.realpath(file))==saves &&
        File.size(file).between?(1,8_000_000)
    },"unexpected disposable save set")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n8:6:1:19\n"+files.size.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaUN04ArcBNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaUN04ArcBNoModal)
  PluginManager.runPlugins
  BlueUnovaUN04ArcBQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
