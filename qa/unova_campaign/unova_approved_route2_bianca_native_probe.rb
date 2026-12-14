# Isolated approved Route 2 V2 story proof. No Striaton map or transfer.
module BlueUnovaApprovedRoute2BiancaQA
  QA=BlueMapIDComposedQA
  def self.bianca
    QA.path_to([51,4]).each { |d| QA.step(d) }
    $game_player.turn_up
    QA.require!($game_player.check_event_trigger_there([0]),"Action did not find V2 Bianca")
    QA.require!($game_map.events.fetch(3).starting,"action did not start Bianca")
    interpreter=QA.start_interpreter(3)
    deadline=System.uptime+75
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Bianca did not finish")
      Graphics.update if interpreter.running?
    end
  end
  def self.sealed
    QA.path_to([51,1]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4047,51,1] && !$game_player.passable?(51,1,8) &&
      !$game_temp.player_transferring,"Striaton exit opened in the closed route fixture")
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"Not a new scratch profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    File.binwrite(File.join(profile,"stage.txt"),"initialize Route 2 scratch")
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==215 && infos.key?(4047) &&
      ![4040,4018,4066,4067].any? { |n| infos.key?(n) },"wrong scratch map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4047,51,1]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(QA.position==[4047,51,1] && $game_map.width==64 && $game_map.height==64 &&
      $game_map.events.size==3,"Unexpected Route 2 V2 topology")
    ss=scene.instance_variable_get(:@spritesets).values.find { |s| s.instance_variable_get(:@unova_route2_qa_chunks) }
    pages=ss && ss.instance_variable_get(:@unova_route2_qa_chunks)
    QA.require!(pages && pages.size==16 && pages.all? { |sprite,_,_| !sprite.disposed? && sprite.bitmap },
      "Missing approved Route 2 V2 artwork")
    sealed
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
    QA.require!($blue_unova_gate_results==[2] && !record.key?(b),"Bianca defeat granted a win flag")
    sealed
    File.binwrite(File.join(profile,"stage.txt"),"Bianca native victory")
    strong=Pokemon.new(:SNIVY,50)
    strong.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    bianca
    QA.require!($blue_unova_gate_results==[2,1] && record[b]==true,"Bianca victory did not grant a win flag")
    sealed
    scene.dispose
    scene=nil
    QA.require!(QA.reload_here==[4047,51,1] && BlueUnovaBiancaScene.progress[b]==true &&
      BlueUnovaBiancaScene.progress[n]==true && !$game_player.passable?(51,1,8),
      "Bianca result or closed exit changed after reopen")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    record=BlueUnovaBiancaScene.progress
    QA.path_to([51,4]).each { |d| QA.step(d) }
    $game_player.turn_up
    QA.require!(!BlueUnovaRoute2Bianca.play && $blue_unova_gate_results==[2,1] && record[b]==true,
      "Bianca battle restarted after persistent victory")
    QA.require!(Dir.children(saves).any? { |f| f.start_with?("File A.") },"Missing disposable save")
    File.binwrite(File.join(profile,"proof.txt"),
      [ENV.fetch("BLUE_MAPID_NONCE"),"UNOVA_APPROVED_ROUTE2_BIANCA_LOSS_WIN_REOPEN_OK","2,1","4047,51,1"].join("\n"))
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
  Spriteset_Map.prepend(UnovaApprovedAccumulaRasterQA)
  Spriteset_Map.prepend(UnovaApprovedRoute2RasterQA)
  BlueUnovaApprovedRoute2BiancaQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
