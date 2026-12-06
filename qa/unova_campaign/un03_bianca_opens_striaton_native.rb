module BlueUnovaStriatonGateQA
  QA=BlueMapIDComposedQA
  FORWARD={"source"=>4047,"event"=>1,"threshold"=>[12,0],"destination"=>4066,"arrival"=>[12,26]}.freeze
  RETURN={"source"=>4066,"event"=>1,"threshold"=>[12,27],"destination"=>4047,"arrival"=>[12,1]}.freeze
  def self.bianca
    QA.path_to([13,2]).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_here([0])
    QA.require!($game_map.events.fetch(2).starting,"action did not start Bianca")
    interpreter=QA.start_interpreter(2)
    deadline=System.uptime+75
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Bianca did not finish")
      Graphics.update if interpreter.running?
    end
  end
  def self.deny
    QA.start_door(FORWARD)
    interpreter=QA.start_interpreter(1)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"closed gate transferred")
      Graphics.update if interpreter.running?
    end
    QA.require!(QA.position==[4047,12,0],"blocked approach stepped into Striaton")
    QA.step(2)
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    File.binwrite(File.join(profile,"stage.txt"),"initialize Route 2 scratch")
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4047,4066].all? { |n| infos.key?(n) } &&
      ![4040,4018,4067,4002].any? { |n| infos.key?(n) },"wrong scratch map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4047,12,1]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    n=BlueUnovaFirstN::DONE
    b=BlueUnovaRoute2Bianca::DONE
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
    type=BlueUnovaRoute2Bianca::TYPE
    unless GameData::TrainerType.exists?(type)
      GameData::TrainerType.register({id:type,real_name:"Rival QA",gender:1,base_money:0,skill_level:32})
    end
    $blue_unova_gate_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        want=[[:LILLIPUP,6,[:LEER,:TACKLE,:ODORSLEUTH]],[:OSHAWOTT,7,[:TACKLE,:TAILWHIP,:WATERGUN]]]
        actual=foe.party.map { |mon| [mon.species,mon.level,mon.moves.map(&:id)] }
        raise "wrong Route 2 Bianca" unless foe.name=="Bianca" && actual==want
        decision=super
        $blue_unova_gate_results<<decision
        decision
      end
    end)
    def BlueUnovaRoute2Bianca.pbMessage(*); end
    # Inject prior BW1 N win and starter only, never Bianca's victory.
    record={n=>true,BlueUnovaStarterGift::SPECIES_KEY=>"SNIVY"}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,record)
    File.binwrite(File.join(profile,"stage.txt"),"Bianca native loss")
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    bianca
    QA.require!($blue_unova_gate_results==[2] && !record.key?(b),"Bianca defeat opened the gate")
    deny
    File.binwrite(File.join(profile,"stage.txt"),"Bianca native victory")
    strong=Pokemon.new(:SNIVY,50)
    strong.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    bianca
    QA.require!($blue_unova_gate_results==[2,1] && record[b]==true,"real Bianca victory did not open the gate")
    File.binwrite(File.join(profile,"stage.txt"),"Striaton arrival and return")
    out=QA.cross(scene,FORWARD)
    QA.require!(QA.position==[4066,12,26] && !$game_map.events.values.any?(&:starting),"wrong Striaton arrival")
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,nil)
    back=QA.cross(scene,RETURN)
    QA.require!(QA.position==[4047,12,1] && !$game_map.events.values.any?(&:starting) &&
      Dir.empty?(saves),"unsafe return or unexpected scratch save")
    QA.require!([out["steps"],back["steps"]]==[3,1],"wrong steps at seam")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:2:3:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRoute2GateNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRoute2GateNoModal)
  PluginManager.runPlugins
  BlueUnovaStriatonGateQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
