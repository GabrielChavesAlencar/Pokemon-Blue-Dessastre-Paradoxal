module BlueMapIDComposedQA
  class Route2NScene < Battle::Scene
    def pbDisplayMessage(*); end
    def pbDisplayPausedMessage(*); end
    def pbDisplayBriefMessage(*); end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(*)
      raise "native N battle refused the selected move" unless block_given? && yield(0)
    end
    def pbChooseTarget(*); 1; end
    def pbStartBattle(battle)
      roster=battle.pbParty(1).map { |p| [p.species,p.level,p.moves.map(&:id),p.gender] }
      raise "wrong BW1 team for N" unless roster==[[:PURRLOIN,7,[:SCRATCH,:GROWL],0]]
      $blue_route2_battles+=1
      super
    end
  end

  def self.fire_n
    e=$game_map.events.values.find { |a| a.name=="N Accumula BW1 QA" }
    require!(e && e.trigger==0 && e.character_name=="NPC_FRLG_Ruin_Maniac","missing N event")
    path_to([20,15]).each { |d| step(d) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"N did not start through the action button")
    runner=start_interpreter(e.id)
    deadline=System.uptime+90
    while runner.running?
      runner.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"N battle failed to finish")
      Graphics.update if runner.running?
    end
  end

  def self.attempt_blocked(door)
    walked=start_door(door)
    runner=start_interpreter(door.fetch("event"))
    deadline=System.uptime+5
    while runner.running?
      runner.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"Route 2 opened before an actual N victory")
      Graphics.update if runner.running?
    end
    require!(position==[4005,15,0] && walked>0,"blocked gate did not leave the player in Accumula")
    walked
  end

  def self.run_route2
    profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    require!(Dir.empty?(saves),"scratch profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    cfg=load_data("Data/blue-mapid-un02-native-config.dat")
    infos=load_data("Data/MapInfos.rxdata")
    require!(infos.is_a?(Hash) && infos.size==216 && infos[4047]&.parent_id==4005 &&
             !infos.key?(4040) && !infos.key?(4066) && !infos.key?(4067) && !infos.key?(4018),
             "isolated Route 2 index changed or downstream map mounted")
    edges=cfg.fetch("edges").to_h { |e| [e.values_at("source","destination"),e] }
    require!(edges.size==16 && edges.key?([4005,4006]) && edges.key?([4005,4004]),"existing Accumula links changed")
    go=edges.fetch([4005,4047])
    back=edges.fetch([4047,4005])
    $data_system.start_map_id=4005
    $data_system.start_x=24
    $data_system.start_y=9
    Game.start_new
    require!(!$DEBUG && position==[4005,24,9] && BlueUnovaBiancaScene.progress.nil?,"invalid scratch start before N")
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    canal={"partner"=>"SNIVY","reading"=>true,"reported"=>false}
    $PokemonGlobal.blue_unova_opening_qa=canal.dup
    $blue_route2_battles=0
    $blue_route2_results=[]
    $blue_route2_dialogue=[]
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      def create_battle_scene; BlueMapIDComposedQA::Route2NScene.new; end
    end)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        raise "wrong Route 2 gate challenger" unless args.size==1 && args[0].name=="N"
        decision=super
        $blue_route2_results << decision
        decision
      end
    end)
    def BlueUnovaFirstN.pbMessage(line)
      $blue_route2_dialogue << line
    end
    File.binwrite(File.join(profile,"stage.txt"),"physical gate before N")
    first_block=attempt_blocked(go)
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{BlueUnovaFirstN::PREVIOUS=>true})
    # The prior Plaza flag is the isolated setup; the winning N flag is never seeded.
    loss=Pokemon.new(:MAGIKARP,2)
    loss.moves.replace([Pokemon::Move.new(:SPLASH)])
    loss.hp=1
    $player.party.replace([loss])
    File.binwrite(File.join(profile,"stage.txt"),"real N loss and second blocked physical gate")
    fire_n
    require!($blue_route2_results==[2] && !BlueUnovaBiancaScene.progress.key?(BlueUnovaFirstN::DONE) &&
             position==[4005,20,15],"the real loss did not leave N unresolved")
    second_block=attempt_blocked(go)
    win=Pokemon.new(:MACHOP,50)
    win.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([win])
    File.binwrite(File.join(profile,"stage.txt"),"real N revenge and native Route 2 crossing")
    fire_n
    require!($blue_route2_results==[2,1] && $blue_route2_battles==2 &&
             BlueUnovaBiancaScene.progress=={BlueUnovaFirstN::PREVIOUS=>true,BlueUnovaFirstN::DONE=>true},
             "only a real N win may unlock the gate")
    receipts=[cross(scene,go)]
    require!(position==[4047,18,32] && $game_map.width==32 && $game_map.height==34 &&
             $game_map.events.size==1,"candidate geometry is not the drafted Route 2")
    File.binwrite(File.join(profile,"stage.txt"),"native Route 2 path, closed north and reciprocal transfer")
    travel=path_to([12,1])
    require!(travel.length>=20,"Route 2 corridor did not load")
    travel.each { |d| step(d) }
    require!(position==[4047,12,1] && !$game_player.passable?(12,1,8),"north exit to Striaton is not blocked")
    receipts << cross(scene,back)
    require!(position==[4005,15,1] && $PokemonGlobal.blue_unova_opening_qa==canal &&
             $blue_route2_dialogue==[BlueUnovaFirstN::CHALLENGE]*2 && BlueUnovaBiancaScene.progress[BlueUnovaFirstN::DONE],
             "return lost N progress or changed Canal")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    proof=[first_block,second_block,travel.length,Dir.children(saves).length].join(",")
    File.binwrite(File.join(profile,"route2-native.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE"),"N:2,1|"+proof]+rows).join("\n"))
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
  BlueMapIDComposedQA.run_route2
rescue Exception => e
  details=e.cause ? [e.cause.class.to_s,e.cause.message]+Array(e.cause.backtrace).first(4) : []
  note=([e.class.to_s,e.message]+details+Array(e.backtrace).first(10)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),note)
  warn note
  exit! 1
end
exit
