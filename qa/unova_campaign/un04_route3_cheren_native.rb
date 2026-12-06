module BlueUnovaRoute3CherenQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaRoute3Cheren

  def self.talk
    $game_player.turn_up
    QA.require!(QA.position==[4048,*EVENT::STAND] && $game_player.direction==8,"not facing Cheren from the approach tile")
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(1).starting,"route action did not start")
    interpreter=QA.start_interpreter(1)
    deadline=System.uptime+100
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected transfer or battle timeout")
      Graphics.update if interpreter.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-cheren-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-cheren-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4048) && ![4002,4035,4040,4066,4076,4078].any? { |n| infos.key?(n) },
                "wrong isolated map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4048,38,14]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    type=EVENT::TYPE
    unless GameData::TrainerType.exists?(type)
      GameData::TrainerType.register({id:type,real_name:"Rival QA",gender:0,base_money:0,skill_level:32})
    end
    %w[SNIVY TEPIG OSHAWOTT].zip(%i[TEPIG OSHAWOTT SNIVY]).each do |chosen, counter|
      foe=EVENT.build_foe(chosen)
      actual=foe.party.map { |m| [m.species,m.level,m.item_id,m.moves.map(&:id)] }
      QA.require!(actual==BlueUnovaWellspringContract.cheren(chosen.to_sym) && actual.first.first==counter,
                  "battle construction differs from BW1 source")
    end
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Cheren battle did not finish" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_unova_cheren_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        actual=foe.party.map { |m| [m.species,m.level,m.item_id,m.moves.map(&:id)] }
        raise "unexpected battle at native event" unless foe.name=="Cheren" &&
          actual==BlueUnovaWellspringContract.cheren(:SNIVY)
        decision=super
        $blue_unova_cheren_results<<decision
        decision
      end
    end)
    def BlueUnovaRoute3Cheren.pbMessage(*); end
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    marks=[BlueUnovaFennelFollowup::RESCUED,BlueUnovaFennelFollowup::GEAR_DELIVERED]
    events=state.fetch("field_events")
    $player.party.replace([Pokemon.new(:SNIVY,20)])
    path=QA.path_to(EVENT::STAND)
    QA.require!(path.length>=14,"unexpected approach")
    path.each { |d| QA.step(d) }
    talk
    QA.require!($blue_unova_cheren_results.empty?,"started before Trio")
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO"),"failed to set Trio control")
    talk
    QA.require!($blue_unova_cheren_results.empty?,"started before C-Gear")
    events["UNOVA"]=marks.dup
    state["current"]="KANTO"
    talk
    QA.require!($blue_unova_cheren_results.empty?,"started outside Unova")
    state["current"]="UNOVA"
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    talk
    QA.require!($blue_unova_cheren_results==[2] && events["UNOVA"]==marks,"defeat advanced the event")
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    talk
    QA.require!($blue_unova_cheren_results==[2,1] && events["UNOVA"]==marks+[EVENT::DONE],
                "actual win missing or flag duplicated")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk
    persisted=$PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")
    QA.require!($blue_unova_cheren_results==[2,1] && persisted==marks+[EVENT::DONE] && Dir.empty?(saves),
                "round trip replayed an earned battle or wrote a save")
    QA.require!([[0,17],[12,0]].all? { |pt| [2,4,6,8].none? { |d| $game_map.passableStrict?(*pt,d) } },
                "Wellspring or Nacrene campaign exit opened")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:3:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaCherenNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaCherenNoModal)
  PluginManager.runPlugins
  BlueUnovaRoute3CherenQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
