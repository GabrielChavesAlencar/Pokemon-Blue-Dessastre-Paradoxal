module BlueUnovaR4BiancaQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaR4Bianca

  def self.talk
    QA.path_to(EVENT::STAND).each { |direction| QA.step(direction) }
    $game_player.turn_up
    QA.require!(QA.position==[4010,*EVENT::STAND] && $game_player.direction==8,"not facing Bianca from the approach tile")
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(2).starting,"route action did not start")
    interpreter=QA.start_interpreter(2)
    deadline=System.uptime+100
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected transfer or battle timeout")
      Graphics.update if interpreter.running?
    end
  end

  OUT={"source"=>4010,"event"=>1,"threshold"=>[22,0],"destination"=>4049,"arrival"=>[21,38]}.freeze
  BACK={"source"=>4049,"event"=>1,"threshold"=>[21,39],"destination"=>4010,"arrival"=>[22,1]}.freeze
  def self.deny
    QA.start_door(OUT)
    it=QA.start_interpreter(1)
    deadline=System.uptime+3
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"north moved without a Bianca victory")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[4010,22,0],"wrong closed gate position")
    QA.step(2)
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-r4-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-r4-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4010,4049].all? { |n| infos.key?(n) } && ![4011,4035,4038,4040,4044,4065].any? { |n| infos.key?(n) },
                "wrong isolated map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4010,22,2]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    type=EVENT::TYPE
    unless GameData::TrainerType.exists?(type)
      GameData::TrainerType.register({id:type,real_name:"Rival QA",gender:1,base_money:0,skill_level:32})
    end
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Bianca battle did not finish" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    %i[SNIVY TEPIG OSHAWOTT].each do |s|
      opponent=EVENT.foe(s.to_s)
      actual=opponent.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
      QA.require!(actual==BlueUnovaRoute4Rivals.party(:bianca,s),"wrong constructed Bianca variant")
    end
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    $blue_r4_bianca_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        actual=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
        raise "wrong BW1 Bianca team" unless foe.name=="Bianca" && actual==BlueUnovaRoute4Rivals.party(:bianca,:SNIVY)
        decision=super
        $blue_r4_bianca_results<<decision
        decision
      end
    end)
    def BlueUnovaR4Bianca.pbMessage(*); end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    marks=EVENT::REQUIRED.dup
    events=state.fetch("field_events")
    events["UNOVA"]=marks.dup
    $player.party.replace([Pokemon.new(:SNIVY,20)])
    talk
    QA.require!($blue_r4_bianca_results.empty?,"started before Insect")
    QA.require!(BlueRegions.award(state,"UNOVA","INSECT"),"couldn't initialize Insect fixture")
    deny
    state["current"]="KANTO"
    talk
    QA.require!($blue_r4_bianca_results.empty?,"started outside Unova")
    state["current"]="UNOVA"
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    talk
    QA.require!($blue_r4_bianca_results==[2] && events["UNOVA"]==marks,"defeat advanced the event")
    deny
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    talk
    QA.require!($blue_r4_bianca_results==[2,1] && events["UNOVA"]==marks+[EVENT::DONE],
                "actual win missing or flag duplicated")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk
    persisted=$PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")
    QA.require!($blue_r4_bianca_results==[2,1] && persisted==marks+[EVENT::DONE] && Dir.empty?(saves),
                "round trip replayed an earned battle or wrote a save")
    QA.cross(scene,OUT)
    QA.require!(QA.position==[4049,21,38] && $game_map.events.size==1 &&
      [[21,0],[0,18]].all? { |at| [2,4,6,8].none? { |d| $game_map.passableStrict?(*at,d) } },
      "unsafe Route 4 entry or unverified Nimbasa/desert exit")
    $PokemonGlobal.blue_regions["current"]="KANTO"
    $PokemonGlobal.blue_regions.fetch("field_events").delete("UNOVA")
    QA.cross(scene,BACK)
    QA.require!(QA.position==[4010,22,1] && Dir.empty?(saves),"unsafe unconditional return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:2:3")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaR4BiancaNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaR4BiancaNoModal)
  PluginManager.runPlugins
  BlueUnovaR4BiancaQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
