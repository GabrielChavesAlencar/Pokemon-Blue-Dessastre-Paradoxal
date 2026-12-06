module BlueUnovaUN04ArcAQA
  QA=BlueMapIDComposedQA
  DOORS=[
    [4048,1,[12,0],4076,[13,22]],
    [4076,1,[13,23],4048,[12,1]],
    [4048,4,[0,17],4035,[40,17]],
    [4035,3,[20,8],4037,[15,20]],
    [4037,1,[15,21],4035,[20,9]],
    [4035,1,[41,17],4048,[1,17]]
  ].map { |row| %w[source event threshold destination arrival].zip(row).to_h.freeze }.freeze

  def self.act(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"Arc A actor not activated")
    it=QA.start_interpreter(id)
    deadline=System.uptime+100
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Arc A action timed out")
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
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-arc-a-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-arc-a-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==211 && [4035,4037,4048,4076].all? { |n| infos.key?(n) } &&
      ![4002,4036,4040,4044,4065,4066,4078].any? { |n| infos.key?(n) },"wrong Arc A index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4048,38,14]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    [BlueUnovaRoute3Cheren::TYPE,BlueUnovaWellspringPlasmaSolo::TYPE,
      BlueUnovaWellspringPlasmaPartner::ALLY,BlueUnovaNacreneN::TYPE].each do |id|
      GameData::TrainerType.register({id:id,real_name:"Unova QA",gender:0,base_money:0,skill_level:32})
    end
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "composed battle did not finish" if @rounds>30
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(idx,*); @battle.allOtherSideBattlers(idx).first&.index || -1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_arc_a_battles=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        tag=args.first.name
        tag=args.size==2 ? "Plasma 2v2" : "Plasma solo" if tag=="Recruta Plasma"
        decision=super
        $blue_arc_a_battles<<[tag,decision]
        decision
      end
    end)
    [BlueUnovaRoute3Cheren,BlueUnovaWellspringPlasmaSolo,BlueUnovaWellspringPlasmaPartner,
     BlueUnovaWellspringReturn,BlueUnovaNacreneN,BlueUnovaNacreneHawes].each do |mod|
      mod.define_singleton_method(:pbMessage) { |*| }
    end
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO"),"could not seed pre-UN04 Trio")
    before=[BlueUnovaFennelFollowup::RESCUED,BlueUnovaFennelFollowup::GEAR_DELIVERED]
    records=state.fetch("field_events")
    records["UNOVA"]=before.dup
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    bag_before=$bag.quantity(:HEALBALL)
    act(2,[24,15])
    QA.require!(records["UNOVA"]==before+[BlueUnovaRoute3Cheren::DONE],"Cheren path not verified")
    walked=[QA.cross(scene,DOORS[0])]
    act(2,[22,9])
    act(2,[22,9])
    QA.require!(records["UNOVA"].last==BlueUnovaWellspringPlasmaPartner::DONE && $PokemonGlobal.partner.nil?,
      "real cave objectives failed")
    walked<<QA.cross(scene,DOORS[1])
    act(3,[16,14])
    QA.require!($bag.quantity(:HEALBALL)==bag_before+3,"no real Route 3 reward")
    walked<<QA.cross(scene,DOORS[2])
    act(2,[19,9])
    walked<<QA.cross(scene,DOORS[3])
    act(2,[9,15])
    QA.require!(records["UNOVA"]==before+[BlueUnovaRoute3Cheren::DONE,BlueUnovaWellspringPlasmaSolo::DONE,
      BlueUnovaWellspringPlasmaPartner::DONE,BlueUnovaWellspringReturn::DONE,BlueUnovaNacreneN::DONE,
      BlueUnovaNacreneHawes::DONE],"composed arc missing progression")
    wanted=[["Cheren",1],["Plasma solo",1],["Plasma 2v2",1],["N",1]]
    QA.require!($blue_arc_a_battles==wanted && !BlueRegions.local_achievements(state,"UNOVA").include?("BASIC"),
      "wrong real battle decisions or early badge")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    act(2,[9,15])
    walked<<QA.cross(scene,DOORS[4])
    walked<<QA.cross(scene,DOORS[5])
    QA.require!(walked.size==6 && QA.position==[4048,1,17] && $blue_arc_a_battles==wanted && $bag.quantity(:HEALBALL)==bag_before+3,
      "composed routes, bag or repeated event failed")
    files=Dir.children(saves)
    QA.require!(files.size<=1 && files.all? { |filename|
      file=File.join(saves,filename)
      filename.match?(/\.rxdata\z/i) && File.file?(file) && File.dirname(File.realpath(file))==saves &&
        File.size(file).between?(1,8_000_000)
    },"unexpected disposable save set")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n4:6:3:6\n"+files.size.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaUN04ArcANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaUN04ArcANoModal)
  PluginManager.runPlugins
  BlueUnovaUN04ArcAQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
