module BlueMapIDComposedQA
  class NTestScene < Battle::Scene
    def pbDisplayMessage(*); end
    def pbDisplayPausedMessage(*); end
    def pbDisplayBriefMessage(*); end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(*)
      raise "native battle refused the selected move" unless block_given? && yield(0)
    end
    def pbChooseTarget(*); 1; end
    def pbStartBattle(battle)
      team=battle.pbParty(1).map { |p| [p.species,p.level,p.moves.map(&:id),p.gender] }
      raise "native battle used the wrong N team: #{team.inspect}" unless team==[[:PURRLOIN,7,[:SCRATCH,:GROWL],0]]
      $blue_n_native_rosters+=1
      super
    end
  end

  def self.fire_first_n
    actor=$game_map.events.values.find { |e| e.name=="N Accumula BW1 QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="NPC_FRLG_Ruin_Maniac","native N actor missing")
    path_to([20,15]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start N")
    interpreter=start_interpreter(actor.id)
    deadline=System.uptime+90
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"N battle did not return safely")
      Graphics.update if interpreter.running?
    end
  end

  def self.run_bianca
    profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    require!(Dir.empty?(saves),"scratch save directory is not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    config=load_data("Data/blue-mapid-un02-native-config.dat")
    infos=load_data("Data/MapInfos.rxdata")
    require!(infos.is_a?(Hash) && infos.size==215 && !infos.key?(4047) && !File.file?("Data/Map4047.rxdata"),"Route 2 must stay unmounted")
    require!(GameData::TrainerType.exists?(:KANTOIAN_FRLG_RUIN_MANIAC),"compiled temporary N trainer type missing")
    edges=config.fetch("edges").to_h { |e| [e.values_at("source","destination"),e] }
    path=[[4005,4006],[4006,4005]]
    require!(edges.size==14 && path.all? { |edge| edges.key?(edge) },"wrong Accumula door topology")
    $data_system.start_map_id=4005
    $data_system.start_x=24
    $data_system.start_y=9
    Game.start_new
    require!(position==[4005,24,9] && !$DEBUG,"wrong focused Accumula start")
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{})
    canal={"partner"=>"SNIVY","reading"=>true,"reported"=>false}
    $PokemonGlobal.blue_unova_opening_qa=canal.dup
    $blue_n_native_rosters=0
    $blue_n_native_results=[]
    $blue_n_native_messages=[]
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      def create_battle_scene; BlueMapIDComposedQA::NTestScene.new; end
    end)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        raise "wrong focused challenger" unless args.size==1 && args[0].name=="N"
        outcome=super
        $blue_n_native_results << outcome
        outcome
      end
    end)
    def BlueUnovaFirstN.pbMessage(line)
      $blue_n_native_messages << line
    end
    losing=Pokemon.new(:MAGIKARP,2)
    losing.moves.replace([Pokemon::Move.new(:SPLASH)])
    losing.hp=1
    $player.party.replace([losing])
    receipt=[]
    initial_money=$player.money
    File.binwrite(File.join(profile,"stage.txt"),"N blocked before Plaza speech")
    fire_first_n
    require!($blue_n_native_results.empty? && BlueUnovaBiancaScene.progress.empty?,"N challenged before speech")
    BlueUnovaBiancaScene.progress[BlueUnovaFirstN::PREVIOUS]=true
    File.binwrite(File.join(profile,"stage.txt"),"N native loss")
    fire_first_n
    require!($blue_n_native_results==[2] && !BlueUnovaBiancaScene.progress.key?(BlueUnovaFirstN::DONE),
             "loss advanced or did not produce the native loss decision")
    require!(position==[4005,20,15],"loss blacked out instead of allowing retry")
    winner=Pokemon.new(:MACHOP,50)
    winner.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([winner])
    File.binwrite(File.join(profile,"stage.txt"),"N native retry victory")
    fire_first_n
    require!($blue_n_native_results==[2,1] && $blue_n_native_rosters==2 &&
             BlueUnovaBiancaScene.progress=={BlueUnovaFirstN::PREVIOUS=>true,BlueUnovaFirstN::DONE=>true},
             "native victory missing or more than N's own progress unlocked")
    require!($player.money==initial_money,"N's temporary type changed money")
    receipt << cross(scene,edges.fetch(path[0]))
    require!($game_map.events.values.any? { |e| e.name=="deliver_report" },"Canal report event missing")
    receipt << cross(scene,edges.fetch(path[1]))
    $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
    fire_first_n
    require!($blue_n_native_results==[2,1] && $blue_n_native_messages==[BlueUnovaFirstN::CHALLENGE]*2 &&
             $PokemonGlobal.blue_unova_opening_qa==canal && Dir.empty?(saves),"N repeated or touched Canal/saves")
    rows=receipt.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    File.binwrite(File.join(profile,"bianca-native.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE"),$blue_n_native_results.join(",")]+rows).join("\n"))
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueMapIDNativeNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueMapIDNativeNoModal)
  PluginManager.runPlugins
  BlueMapIDComposedQA.run_bianca
rescue Exception => e
  note=([e.class.to_s,e.message]+Array(e.backtrace).first(10)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),note)
  warn note
  exit! 1
end
exit
