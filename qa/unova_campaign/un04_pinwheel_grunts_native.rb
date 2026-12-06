module BlueUnovaPinwheelGruntsQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaPinwheelGrunts
  GATE=BlueUnovaPinwheelGate

  def self.act(index)
    QA.path_to(EVENT::POS.fetch(index)).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    id=index+1
    QA.require!($game_map.events.fetch(id).starting,"forest action not started")
    it=QA.start_interpreter(id)
    deadline=System.uptime+110
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"forest event timed out")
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
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-pinwheel-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-pinwheel-regions.rb",Dir.pwd)
    Game_Map.prepend(GATE::ScratchMapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4044) && ![4010,4035,4040,4048,4065].any? { |n| infos.key?(n) },
      "wrong isolated encounter context")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4044,46,29]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    GameData::TrainerType.register({id:EVENT::TYPE,real_name:"Plasma QA",gender:0,base_money:0,skill_level:32})
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Pinwheel battle did not finish" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_pinwheel_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        index=foe.id-43110
        step=BlueUnovaPinwheelGrunts::STEPS.fetch(index)
        actual=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        raise "wrong Pinwheel BW1 roster" unless foe.name=="Recruta Plasma" &&
          actual==BlueUnovaPinwheelContract::PARTIES.fetch(step) && foe.party.all? { |m| m.item_id.nil? }
        decision=super
        $blue_pinwheel_results << [index,decision]
        decision
      end
    end)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"unable to prepare Basic")
    records=state.fetch("field_events")
    pre=[GATE::THEFT,GATE::PLAN]
    records["UNOVA"]=pre.dup
    QA.require!(GATE.restore($game_map),"could not open the inner trail after the prepared plan")
    strong=-> do
      mon=Pokemon.new(:SNIVY,95)
      mon.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
      mon
    end
    $player.party.replace([strong.call])
    act(3)
    QA.require!($blue_pinwheel_results.empty? && records["UNOVA"]==pre,"last grunt allowed out of order")
    state["current"]="KANTO"
    act(0)
    QA.require!($blue_pinwheel_results.empty? && records["UNOVA"]==pre,"started outside Unova")
    state["current"]="UNOVA"
    EVENT::STEPS.each_with_index do |step,i|
      if i==3
        weak=Pokemon.new(:MAGIKARP,2)
        weak.moves.replace([Pokemon::Move.new(:SPLASH)])
        weak.hp=1
        $player.party.replace([weak])
        act(i)
        QA.require!($blue_pinwheel_results.last==[i,2] && !records["UNOVA"].include?(EVENT.flag(step)),
          "last grunt loss advanced")
        $player.party.replace([strong.call])
      end
      act(i)
      QA.require!(records["UNOVA"]==pre+EVENT::STEPS.first(i+1).map { |name| EVENT.flag(name) },
        "wrong Pinwheel progress after "+step.to_s)
    end
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    act(3)
    QA.require!($blue_pinwheel_results==[[0,1],[1,1],[2,1],[3,2],[3,1]] && Dir.empty?(saves) &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(20,0,d) },"unexpected replay, save or Skyarrow access")
    QA.require!($PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")==
      pre+EVENT::STEPS.map { |step| EVENT.flag(step) },"reopen lost the four independent marks")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1:1:1:2:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaPinwheelGruntsNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaPinwheelGruntsNoModal)
  PluginManager.runPlugins
  BlueUnovaPinwheelGruntsQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
