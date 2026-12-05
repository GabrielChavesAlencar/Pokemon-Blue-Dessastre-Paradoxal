module BlueMapIDComposedQA
  class RivalTestScene < Battle::Scene
    def pbDisplayMessage(*); end
    def pbDisplayPausedMessage(*); end
    def pbDisplayBriefMessage(*); end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(*)
      raise "native battle refused the selected move" unless block_given? && yield(0)
    end
    def pbChooseTarget(*); 1; end
    def pbStartBattle(battle)
      team=battle.pbParty(1).map { |p| [p.species,p.level] }
      expected=$blue_rival_expected.first.is_a?(Array) ? $blue_rival_expected : [$blue_rival_expected]
      if expected.length==2
        moves=battle.pbParty(1).map { |mon| mon.moves.map(&:id) }
        raise "wrong Route 2 Bianca moves" unless moves==[[:LEER,:TACKLE,:ODORSLEUTH],[:TACKLE,:TAILWHIP,:WATERGUN]]
      end
      raise "wrong native BW1 roster: #{team.inspect}" unless team==expected
      if $blue_rival_expected.first==:PURRLOIN
        mon=battle.pbParty(1).first
        raise "wrong BW1 N moves or gender" unless mon.moves.map(&:id)==[:SCRATCH,:GROWL] && mon.gender==0
      end
      $blue_rival_native_rosters+=1
      super
    end
  end

  def self.fire_starter_gift
    actor=$game_map.events.values.find { |e| e.name=="Presente inicial BW1 QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="Object ball","native starter gift missing")
    path_to([8,6]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start starter gift")
    interpreter=start_interpreter(actor.id)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"starter gift did not finish safely")
      Graphics.update if interpreter.running?
    end
  end

  def self.fire_bianca_battle
    actor=$game_map.events.values.find { |e| e.name=="Bianca primeira batalha BW1 QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="NPC_B1W1_Bianca","native Bianca actor missing")
    path_to([10,6]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start Bianca")
    interpreter=start_interpreter(actor.id)
    deadline=System.uptime+90
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"Bianca battle did not return safely")
      Graphics.update if interpreter.running?
    end
  end

  def self.fire_cheren_battle
    actor=$game_map.events.values.find { |e| e.name=="Cheren primeira batalha BW1 QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="NPC_B1W1_Cheren","native Cheren actor missing")
    path_to([12,6]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start Cheren")
    interpreter=start_interpreter(actor.id)
    deadline=System.uptime+90
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"Cheren battle did not return safely")
      Graphics.update if interpreter.running?
    end
  end

  def self.fire_story_cue
    e=$game_map.events.values.find { |event| event.name=="Cena BW1" }
    require!(e && e.trigger==1 && [e.x,e.y]==[7,5],"native Bianca cue missing")
    steps=start_door({"event"=>e.id,"source"=>4078,"threshold"=>[7,5]})
    runner=start_interpreter(e.id)
    deadline=System.uptime+3
    while runner.running?
      runner.update
      Graphics.update
      require!(System.uptime<deadline,"scene interpreter did not finish")
    end
    steps
  end
  def self.fire_mom_xtransceiver
    actor=$game_map.events.values.find { |e| e.name=="Mae BW1 Xtransceiver QA" }
    require!(actor && actor.trigger==0 && actor.character_name=="NPC_FRLG_Daisy_Oak","native mother actor missing")
    path_to([11,8]).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action button did not start mother")
    interpreter=start_interpreter(actor.id)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"Xtransceiver handover did not finish")
      Graphics.update if interpreter.running?
    end
  end

  def self.use_actor(name,sprite,approach,seconds=5)
    e=$game_map.events.values.find { |actor| actor.name==name }
    require!(e && e.trigger==0 && e.character_name==sprite,"missing native actor #{name}")
    path_to(approach).each { |direction| step(direction) }
    $game_player.turn_up
    require!($game_player.check_event_trigger_there([0]),"action did not start #{name}")
    interpreter=start_interpreter(e.id)
    deadline=System.uptime+seconds
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"event failed to finish: #{name}")
      Graphics.update if interpreter.running?
    end
  end

  def self.use_cue(name,target)
    e=$game_map.events.values.find { |actor| actor.name==name }
    require!(e && e.trigger==1 && [e.x,e.y]==target,"missing native cue #{name}")
    start_door({"event"=>e.id,"source"=>$game_map.map_id,"threshold"=>target})
    interpreter=start_interpreter(e.id)
    deadline=System.uptime+5
    while interpreter.running?
      interpreter.update
      require!(!$game_temp.player_transferring && System.uptime<deadline,"cue #{name} failed to finish")
      Graphics.update if interpreter.running?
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

  def self.run_bianca
    profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    require!(Dir.empty?(saves),"scratch save directory is not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    cfg=load_data("Data/blue-mapid-un02-native-config.dat")
    infos=load_data("Data/MapInfos.rxdata")
    require!(infos.is_a?(Hash) && infos.size==216 && infos.key?(4000) && infos[4047]&.parent_id==4005 &&
             ![4018,4040,4066,4067].any? { |id| infos.key?(id) },"UN02 complete fixture index drift")
    edges=cfg.fetch("edges").to_h { |e| [e.values_at("source","destination"),e] }
    path=[[4000,4001],[4001,4002],[4002,4078],[4078,4002],[4002,4003],
          [4003,4002],[4002,4004],[4004,4005],[4005,4006],[4006,4005],[4005,4047],[4047,4005]]
    require!(edges.size==16 && path.all? { |p| edges.key?(p) },"UN02 opening door topology drift")
    $data_system.start_map_id=4000
    $data_system.start_x=8
    $data_system.start_y=6
    Game.start_new
    require!(!$DEBUG && position==[4000,8,6],"scratch bedroom didn't start at the gift")
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $player.party.clear
    canal={"partner"=>"TEPIG","reading"=>false,"reported"=>false}
    $PokemonGlobal.blue_unova_opening_qa=canal.dup
    item=BlueUnovaMomXtransceiver::ITEM
    BlueUnovaMomXtransceiver.load_overlay_item!
    require!(GameData::Item.get(item).is_key_item? && $bag.quantity(item)==0 &&
             !$player.has_pokedex && $bag.quantity(:TOWNMAP)==0 &&
             BlueUnovaBiancaScene.progress.nil?,"starting fixture already granted progress or items")
    $blue_rival_native_results=[]
    $blue_rival_native_rosters=0
    $blue_rival_expected=nil
    $blue_unova_demo_success=0
    $blue_unova_lines=Hash.new { |hash,key| hash[key]=[] }
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      def create_battle_scene; BlueMapIDComposedQA::RivalTestScene.new; end
    end)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        expected={"Bianca"=>:UNOVAIAN_B1W1_BIANCA,"Cheren"=>:UNOVAIAN_B1W1_CHEREN,"N"=>:KANTOIAN_FRLG_RUIN_MANIAC}
        foe=args[0]
        raise "unexpected native challenger" unless args.size==1 && expected[foe.name]==foe.trainer_type
        outcome=super
        $blue_rival_native_results << [foe.name,outcome]
        outcome
      end
    end)
    BlueUnovaCaptureDemo::Scene.prepend(Module.new do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
    end)
    BlueUnovaCaptureDemo.singleton_class.prepend(Module.new do
      def run
        before=[$player,$PokemonStorage,$bag,$stats,$PokemonGlobal]
        ids=before.map(&:object_id)
        bytes=Marshal.dump(before)
        result=super
        after=[$player,$PokemonStorage,$bag,$stats,$PokemonGlobal]
        raise "native capture demo changed player state" unless ids==after.map(&:object_id) && bytes==Marshal.dump(after)
        $blue_unova_demo_success+=1 if result==true
        result
      end
    end)
    [BlueUnovaFirstBianca,BlueUnovaFirstCheren,BlueUnovaMomXtransceiver,BlueUnovaBiancaScene,
     BlueUnovaJuniperLab,BlueUnovaTownMap,BlueUnovaRouteGroup,BlueUnovaCaptureTutorial,
     BlueUnovaAccumulaCenter,BlueUnovaPlasmaSpeech,BlueUnovaFirstN].each do |mod|
      mod.define_singleton_method(:pbMessage) { |line| $blue_unova_lines[self] << line }
    end
    def BlueUnovaStarterGift.pbMessage(_prompt,choices,_default)
      raise "wrong starter menu" unless choices.size==4
      0
    end
    earned={}
    mark=lambda do |done|
      earned[done]=true
      expected=earned.merge(BlueUnovaStarterGift::SPECIES_KEY=>"SNIVY")
      require!(BlueUnovaBiancaScene.progress==expected,"incorrect progress after #{done}")
    end
    receipts=[]
    walk=lambda { |i| receipts << cross(scene,edges.fetch(path[i])) }
    stage=lambda { |name| File.binwrite(File.join(profile,"stage.txt"),name) }
    stage.call("starter and two BW1 rivals")
    fire_starter_gift
    mark.call(BlueUnovaStarterGift::DONE)
    starter=$player.party.first
    require!($player.party.size==1 && starter.species==:SNIVY && starter.level==5,"wrong real starter")
    # Deterministic battle setup in QA only; do not seed any campaign flags.
    starter.level=50
    starter.calc_stats
    starter.heal
    starter.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $blue_rival_expected=[:OSHAWOTT,5]
    fire_bianca_battle
    mark.call(BlueUnovaFirstBianca::DONE)
    $blue_rival_expected=[:TEPIG,5]
    fire_cheren_battle
    mark.call(BlueUnovaFirstCheren::DONE)
    stage.call("Xtransceiver and Bianca home")
    walk.call(0)
    fire_mom_xtransceiver
    mark.call(BlueUnovaMomXtransceiver::DONE)
    require!($bag.quantity(item)==1,"no actual Xtransceiver")
    walk.call(1)
    walk.call(2)
    fire_story_cue
    mark.call(BlueUnovaBiancaScene::VISIT)
    walk.call(3)
    stage.call("Juniper laboratory and Town Map")
    walk.call(4)
    use_actor("Juniper BW1 QA","NPC_DPP_Professor_Oak",[11,6])
    mark.call(BlueUnovaJuniperLab::DONE)
    require!($player.has_pokedex,"no actual Pokédex")
    walk.call(5)
    use_actor("Mae BW1 Town Map QA","NPC_FRLG_Daisy_Oak",[24,11])
    mark.call(BlueUnovaTownMap::DONE)
    require!($bag.quantity(:TOWNMAP)==1,"no actual Town Map")
    stage.call("Route 1 group, animated capture and five Poké Balls")
    walk.call(6)
    use_cue("Encontro do grupo BW1 QA",[5,18])
    mark.call(BlueUnovaRouteGroup::DONE)
    before_balls=$bag.quantity(:POKEBALL)
    use_actor("Juniper Captura BW1 QA","NPC_DPP_Professor_Oak",[10,16],65)
    earned[BlueUnovaCaptureTutorial::PROOF]=true
    mark.call(BlueUnovaCaptureTutorial::DONE)
    require!($bag.quantity(:POKEBALL)==before_balls+5 && $blue_unova_demo_success==1,
             "capture did not produce exactly five Poké Balls")
    use_actor("Juniper Captura BW1 QA","NPC_DPP_Professor_Oak",[10,16])
    require!($bag.quantity(:POKEBALL)==before_balls+5 && $blue_unova_demo_success==1,
             "capture/reward repeated")
    stage.call("Accumula Center, Plasma and real victory against N")
    walk.call(7)
    walk.call(8)
    use_actor("Juniper Centro BW1 QA","NPC_DPP_Professor_Oak",[8,8])
    mark.call(BlueUnovaAccumulaCenter::DONE)
    walk.call(9)
    use_cue("Discurso Plasma BW1 QA",[18,16])
    mark.call(BlueUnovaPlasmaSpeech::DONE)
    stage.call("real Plaza speech completed, Route 2 gate still blocked before N")
    before_n_walk=attempt_blocked(edges.fetch(path[10]))
    require!(!BlueUnovaBiancaScene.progress.key?(BlueUnovaFirstN::DONE),"gate attempt changed N progress")
    stage.call("real victory against N")
    $blue_rival_expected=[:PURRLOIN,7]
    use_actor("N Accumula BW1 QA","NPC_FRLG_Ruin_Maniac",[20,15],90)
    mark.call(BlueUnovaFirstN::DONE)
    require!($blue_rival_native_results==[["Bianca",1],["Cheren",1],["N",1]] &&
             $blue_rival_native_rosters==3 && earned.size==13 && position==[4005,20,15],"incomplete native prologue")
    stage.call("Route 2 first arrival and one native shoes cue")
    shoes=BlueUnovaRoute2Shoes
    def BlueUnovaRoute2Shoes.pbMessage(line)
      $blue_unova_lines[BlueUnovaRoute2Shoes] << line
    end
    preexisting=$player.has_running_shoes ? 1 : 0
    initial_runstyle=$PokemonSystem.runstyle
    expected_shoes_lines=[preexisting==1 ? shoes::ALREADY : shoes::GIFT]
    walk.call(10)
    require!(position==[4047,18,32] && $game_map.width==32 && $game_map.height==34 &&
             $game_map.events.size==3,"wrong Route 2 layout or landing")
    require!(!BlueUnovaBiancaScene.progress.key?(shoes::DONE),"shoes registered before native cue")
    use_cue("Tenis de Corrida BW1 QA",shoes::CUE)
    require!($player.has_running_shoes && $PokemonSystem.runstyle==initial_runstyle &&
             $blue_unova_lines[shoes]==expected_shoes_lines && BlueUnovaBiancaScene.progress[shoes::DONE],
             "first native cue did not grant or preserve running exactly once")
    route_steps=path_to([12,1])
    require!(route_steps.length>=20,"Route 2 corridor missing")
    route_steps.each { |direction| step(direction) }
    require!(position==[4047,12,1] && !$game_player.passable?(12,1,8),"Striaton edge opened unexpectedly")
    stage.call("Route 2 native Bianca loss, retry and win")
    bianca=BlueUnovaRoute2Bianca
    def BlueUnovaRoute2Bianca.pbMessage(line)
      $blue_unova_lines[BlueUnovaRoute2Bianca] << line
    end
    $blue_rival_expected=[[:LILLIPUP,6],[:OSHAWOTT,7]]
    loss=Pokemon.new(:MAGIKARP,2)
    loss.moves.replace([Pokemon::Move.new(:SPLASH)])
    loss.hp=1
    $player.party.replace([loss])
    use_actor("Bianca Rota 2 BW1 QA","NPC_B1W1_Bianca",bianca::APPROACH,90)
    require!($blue_rival_native_results.last==["Bianca",2] && !BlueUnovaBiancaScene.progress.key?(bianca::DONE),
             "native loss did not preserve retry")
    $player.party.replace([starter])
    use_actor("Bianca Rota 2 BW1 QA","NPC_B1W1_Bianca",bianca::APPROACH,90)
    require!($blue_rival_native_results.last(2)==[["Bianca",2],["Bianca",1]] &&
             $blue_rival_native_rosters==5 && BlueUnovaBiancaScene.progress[bianca::DONE],
             "native win did not resolve Bianca")
    expected_progress=earned.merge(BlueUnovaStarterGift::SPECIES_KEY=>"SNIVY",shoes::DONE=>true,bianca::DONE=>true)
    walk.call(11)
    require!(position==[4005,15,1] && BlueUnovaBiancaScene.progress==expected_progress,
             "return landing or native campaign state changed")
    require!($PokemonGlobal.blue_unova_opening_qa==canal && $player.party.length==1 &&
             $player.party.first.equal?(starter) && $bag.quantity(item)==1 && $bag.quantity(:TOWNMAP)==1 &&
             $bag.quantity(:POKEBALL)==before_balls+5,"final state contaminated or reward lost")
    require!($blue_unova_lines[BlueUnovaCaptureTutorial]==[BlueUnovaCaptureTutorial::MESSAGE] &&
             $blue_unova_lines[BlueUnovaBiancaScene]==BlueUnovaBiancaScene::LINES &&
             $blue_unova_lines[BlueUnovaRouteGroup]==BlueUnovaRouteGroup::LINES &&
             $blue_unova_lines[BlueUnovaAccumulaCenter]==BlueUnovaAccumulaCenter::LINES &&
             $blue_unova_lines[BlueUnovaPlasmaSpeech]==BlueUnovaPlasmaSpeech::LINES,"native dialogue evidence incomplete")
    stage.call("Route 2 reentry and manual scratch save in Accumula")
    walk.call(10)
    use_cue("Tenis de Corrida BW1 QA",shoes::CUE)
    use_actor("Bianca Rota 2 BW1 QA","NPC_B1W1_Bianca",bianca::APPROACH)
    walk.call(11)
    require!(position==[4005,15,1] && $blue_unova_lines[shoes]==expected_shoes_lines &&
             BlueUnovaBiancaScene.progress==expected_progress && $player.has_running_shoes,
             "reentry repeated the shoes gift or lost state")
    slot=SaveData.get_full_path("File A")
    require!(File.dirname(File.expand_path(slot)).downcase==saves.downcase &&
             !File.exist?(slot) && Game.save("File A",safe:true),"native scratch File A failed")
    data=SaveData.read_from_file(slot)
    require!(SaveData.valid?(data) && data.fetch(:player).has_running_shoes &&
             data.fetch(:map_factory).map.map_id==4005,"native slot did not store Route 2 return and running")
    stage.call("actual Game.load from scratch slot and repeat cue")
    previous_player=$player
    saved_bytes=File.binread(slot)
    scene.dispose
    scene=nil
    # Decades tracks loaded values within a process; mirror the proven UR03 reload.
    SaveData.mark_values_as_unloaded
    Game.load(data)
    require!($scene.is_a?(Scene_Map),"native reload did not produce a map scene")
    require!(!$player.equal?(previous_player) && $player.has_running_shoes,"real load did not rehydrate the player or shoes")
    require!(position==[4005,15,1],"real load returned to #{position.inspect} instead of Accumula")
    require!(BlueUnovaBiancaScene.progress==expected_progress,"real load lost BW1 progress")
    require!($PokemonSystem.runstyle==initial_runstyle,"real load changed run preference")
    require!(saved_bytes==File.binread(slot),"native reload rewrote the scratch slot")
    $scene.createSpritesets
    scene=$scene
    Graphics.transition(0)
    $game_system.encounter_disabled=true
    walk.call(10)
    use_cue("Tenis de Corrida BW1 QA",shoes::CUE)
    use_actor("Bianca Rota 2 BW1 QA","NPC_B1W1_Bianca",bianca::APPROACH)
    walk.call(11)
    require!($blue_unova_lines[bianca].length==2 && $blue_rival_native_rosters==5,
             "reentry repeated the Route 2 Bianca fight")
    require!(position==[4005,15,1] && $blue_unova_lines[shoes]==expected_shoes_lines && $player.has_running_shoes &&
             BlueUnovaBiancaScene.progress==expected_progress && $PokemonGlobal.blue_unova_opening_qa==canal,
             "native reload repeated the shoes gift or changed Canal/flags")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    scratch_saves=Dir.children(saves).length
    File.binwrite(File.join(profile,"route2-native.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE"),"FLAGS:13,RIVALS:1:1:1,DEMO:1,BALLS:5,PRE_N:#{before_n_walk},CORRIDOR:#{route_steps.length},SCRATCH:#{scratch_saves},SHOES:#{preexisting}:1,RELOAD:1,REENTRY:2,ROUTE2_BIANCA:2:1"]+rows).join("\n"))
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
  details=e.cause ? [e.cause.class.to_s,e.cause.message]+Array(e.cause.backtrace).first(4) : []
  note=([e.class.to_s,e.message]+details+Array(e.backtrace).first(10)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),note)
  warn note
  exit! 1
end
exit
