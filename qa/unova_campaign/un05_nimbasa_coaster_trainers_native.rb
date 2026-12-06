module BlueUnovaNimbasaCoasterTrainersQA
  QA=BlueMapIDComposedQA
  C=BlueUnovaNimbasaCoaster
  RIDES=[
    [1,[10,30],[16,29]], [4,[22,25],[30,24]], [7,[36,20],[27,14]], [9,[22,11],[14,8]],
    [10,[14,9],[23,11]], [8,[28,14],[35,20]], [5,[29,24],[21,25]], [2,[15,29],[9,30]]
  ].map { |id,pos,land| {"source"=>4039,"event"=>id,"threshold"=>pos,"destination"=>4039,"arrival"=>land}.freeze }.freeze
  def self.inert(trigger,next_direction)
    QA.start_door(trigger)
    it=QA.start_interpreter(trigger.fetch("event"))
    deadline=System.uptime+110
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"inactive fixture triggered a ride")
      Graphics.update if it.running?
    end
    QA.step(next_direction)
  end

  def self.trainer_ride(scene,ride)
    steps=QA.start_door(ride)
    it=QA.start_interpreter(ride.fetch("event"))
    deadline=System.uptime+110
    until $game_temp.player_transferring
      it.update
      break if $game_temp.player_transferring
      QA.require!(it.running? && System.uptime<deadline,
                  "trainer ride didn't transfer after decisions #{$blue_nim_gym_battles.inspect}")
      Graphics.update
    end
    requested=[$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]
    QA.require!(requested==[4039,*ride.fetch("arrival")],"trainer ride requested wrong platform")
    scene.transfer_player
    it.update
    QA.require!(QA.position==requested && !$game_temp.player_transferring,"trainer ride didn't arrive")
    {"steps"=>steps,"to"=>requested}
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-coaster-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-coaster-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4039) && ![4038,4040,4049,4050].any? { |n| infos.key?(n) },
      "wrong gym fixture")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4039,7,34]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    region=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=region
    QA.require!(BlueRegions.award(region,"UNOVA","INSECT"),"Insect fixture not available")
    flags=region.fetch("field_events")
    flags["UNOVA"]=[C::READY]
    foe_module=BlueUnovaNimbasaCoasterTrainers
    GameData::TrainerType.register({id:BlueUnovaNimbasaCoasterTrainers::TYPE,real_name:"Nimbasa QA",gender:0,base_money:0,skill_level:32})
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Nimbasa gym trainer battle did not finish" if @rounds>28
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_nim_gym_battles=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        role=foe.name.downcase.to_sym
        actual=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        raise "wrong BW1 coaster trainer party" unless actual==BlueUnovaNimbasaBW1::GYM_TRAINERS.fetch(role) &&
          foe.party.all? { |m| m.item_id.nil? }
        decision=super
        $blue_nim_gym_battles << [role,decision]
        decision
      end
    end)
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    inert(RIDES[0],4)
    QA.require!($blue_nim_gym_battles==[[:magnolia,2]] && flags["UNOVA"]==[C::READY],
      "first trainer loss started cart or progressed")
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:ICEBEAM)])
    $player.party.replace([strong])
    travel=[trainer_ride(scene,RIDES[0])]
    a={"source"=>4039,"event"=>3,"threshold"=>C::SWITCHES.fetch(:a)}
    b={"source"=>4039,"event"=>6,"threshold"=>C::SWITCHES.fetch(:b)}
    inert(a,2)
    inert(a,2)
    travel<<QA.cross(scene,RIDES[1])
    inert(b,2)
    travel<<QA.cross(scene,RIDES[2])
    travel<<trainer_ride(scene,RIDES[3])
    wanted=[[:magnolia,2],[:magnolia,1],[:cody,1],[:rolan,1],[:colette,1]]
    expected=[C::READY,foe_module.flag(:magnolia),foe_module.flag(:cody),C::MARKS[:a],foe_module.flag(:rolan),C::MARKS[:b],
              foe_module.flag(:colette)]
    QA.require!($blue_nim_gym_battles==wanted && flags["UNOVA"]==expected,"unexpected gym trainers or order")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(region))
    QA.path_to([10,5]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4039,10,5] && $game_map.events.size==10,"Elesa event installed prematurely")
    $PokemonGlobal.blue_regions["current"]="KANTO"
    RIDES[4..].each { |ride| travel<<QA.cross(scene,ride) }
    QA.require!(travel.size==8 && QA.position==[4039,9,30] && Dir.empty?(saves) &&
      $blue_nim_gym_battles==wanted,"coaster safe reverse route missing")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:1:1:1:8")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNimbasaCoasterTrainersNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNimbasaCoasterTrainersNoModal)
  PluginManager.runPlugins
  BlueUnovaNimbasaCoasterTrainersQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
