module BlueUnovaStriatonGateQA
  QA=BlueMapIDComposedQA
  FORWARD={"source"=>4047,"event"=>1,"threshold"=>[12,0],"destination"=>4066,"arrival"=>[12,26]}.freeze
  RETURN={"source"=>4066,"event"=>1,"threshold"=>[12,27],"destination"=>4047,"arrival"=>[12,1]}.freeze
  ACC_IN={"source"=>4005,"event"=>1,"threshold"=>[15,0],"destination"=>4047,"arrival"=>[18,32]}.freeze
  ACC_OUT={"source"=>4047,"event"=>3,"threshold"=>[18,33],"destination"=>4005,"arrival"=>[15,1]}.freeze
  def self.battle_at(point)
    QA.path_to(point).each { |d| QA.step(d) }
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
  def self.deny(door)
    QA.start_door(door)
    interpreter=QA.start_interpreter(1)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"closed gate transferred")
      Graphics.update if interpreter.running?
    end
    QA.require!(QA.position==[door.fetch("source"),*door.fetch("threshold")],"blocked approach stepped into Striaton")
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
    QA.require!(infos.size==210 && [4005,4047,4066].all? { |n| infos.key?(n) } &&
      ![4040,4018,4067,4002].any? { |n| infos.key?(n) },"wrong scratch map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4005,20,16]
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
        wanted={"N"=>[[:PURRLOIN,7,[:SCRATCH,:GROWL]]],
                "Bianca"=>[[:LILLIPUP,6,[:LEER,:TACKLE,:ODORSLEUTH]],[:OSHAWOTT,7,[:TACKLE,:TAILWHIP,:WATERGUN]]]}
        actual=foe.party.map { |mon| [mon.species,mon.level,mon.moves.map(&:id)] }
        raise "wrong BW1 battle roster" unless actual==wanted.fetch(foe.name)
        raise "N must use the BW1 male Purrloin" if foe.name=="N" && foe.party.first.gender!=0
        decision=super
        $blue_unova_gate_results<<[foe.name,decision]
        decision
      end
    end)
    def BlueUnovaRoute2Bianca.pbMessage(*); end
    def BlueUnovaFirstN.pbMessage(*); end
    # Seed the speech and starter identity only; both wins come from the engine.
    record={BlueUnovaPlasmaSpeech::DONE=>true,BlueUnovaStarterGift::SPECIES_KEY=>"SNIVY"}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,record)
    weak=-> do
      poke=Pokemon.new(:MAGIKARP,2)
      poke.moves.replace([Pokemon::Move.new(:SPLASH)])
      poke.hp=1
      poke
    end
    strong=-> do
      poke=Pokemon.new(:SNIVY,50)
      poke.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
      poke
    end
    File.binwrite(File.join(profile,"stage.txt"),"N defeat and retry")
    $player.party.replace([weak.call])
    battle_at([20,15])
    QA.require!($blue_unova_gate_results==[["N",2]] && !record.key?(n),"N defeat advanced the gate")
    deny(ACC_IN)
    $player.party.replace([strong.call])
    battle_at([20,15])
    QA.require!($blue_unova_gate_results.last==["N",1] && record[n]==true,"N win did not unlock Route 2")
    QA.cross(scene,ACC_IN)
    File.binwrite(File.join(profile,"stage.txt"),"Bianca defeat and retry")
    $player.party.replace([weak.call])
    battle_at([13,2])
    QA.require!($blue_unova_gate_results.last==["Bianca",2] && !record.key?(b),"Bianca defeat advanced the gate")
    deny(FORWARD)
    $player.party.replace([strong.call])
    battle_at([13,2])
    QA.require!($blue_unova_gate_results==[["N",2],["N",1],["Bianca",2],["Bianca",1]] &&
      record[n]==true && record[b]==true,"actual BW1 victories missing")
    File.binwrite(File.join(profile,"stage.txt"),"Striaton arrival and return to Accumula")
    QA.cross(scene,FORWARD)
    QA.require!(QA.position==[4066,12,26] && !$game_map.events.values.any?(&:starting),"wrong Striaton arrival")
    QA.cross(scene,RETURN)
    QA.require!(QA.position==[4047,12,1] && !$game_map.events.values.any?(&:starting),"wrong Route 2 return")
    QA.cross(scene,ACC_OUT)
    QA.require!(QA.position==[4005,15,1] && !$game_map.events.values.any?(&:starting) &&
      Dir.empty?(saves) && record[n] && record[b],"wrong final return or state")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:2:1:4:2")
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
