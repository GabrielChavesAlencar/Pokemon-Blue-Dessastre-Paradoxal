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
      raise "wrong native BW1 rival roster: #{team.inspect}" unless team==[[$blue_rival_expected,5]]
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
    require!(infos.is_a?(Hash) && infos.size==215 && infos.key?(4000) && !infos.key?(4047) && !File.file?("Data/Map4047.rxdata"),"Xtransceiver fixture index drift")
    edges=cfg.fetch("edges").to_h { |e| [e.values_at("source","destination"),e] }
    path=[[4000,4001],[4001,4000],[4000,4001],[4001,4002],[4002,4078],[4078,4002],[4002,4001]]
    require!(edges.size==14 && path.all? { |p| edges.key?(p) },"bedroom stair topology drift")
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
    require!([:UNOVAIAN_B1W1_BIANCA,:UNOVAIAN_B1W1_CHEREN].all? { |type| GameData::TrainerType.exists?(type) },
             "compiled BW1 rival trainer types missing")
    $blue_rival_native_rosters=0
    $blue_rival_native_results=[]
    $blue_cheren_messages=[]
    $blue_gift_index=nil
    $blue_rival_expected=nil
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      def create_battle_scene; BlueMapIDComposedQA::RivalTestScene.new; end
    end)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        expected={"Bianca"=>:UNOVAIAN_B1W1_BIANCA,"Cheren"=>:UNOVAIAN_B1W1_CHEREN}
        foe=args[0]
        raise "wrong focused challenger" unless args.size==1 && expected[foe.name]==foe.trainer_type
        raise "Cheren did not heal the team before combat" if foe.name=="Cheren" &&
          !$player.party.reject(&:egg?).all? { |p| p.hp==p.totalhp && p.status==:NONE }
        outcome=super
        $blue_rival_native_results << [foe.name,outcome]
        outcome
      end
    end)
    def BlueUnovaFirstBianca.pbMessage(_line); end
    def BlueUnovaFirstCheren.pbMessage(line)
      $blue_cheren_messages << line
    end
    def BlueUnovaStarterGift.pbMessage(_prompt,_choices,_default)
      $blue_gift_index
    end
    item=BlueUnovaMomXtransceiver::ITEM
    require!(!GameData::Item.exists?(item),"Xtransceiver unexpectedly in stock")
    count=GameData::Item::DATA.size
    BlueUnovaMomXtransceiver.load_overlay_item!
    info=GameData::Item.get(item)
    require!(GameData::Item::DATA.size==count+1 && info.is_key_item? &&
             info.pocket==GameData::Item.get(:TOWNMAP).pocket && info.field_use==0 && info.battle_use==0,
             "overlay did not register one non-usable key item")
    $blue_x_messages=[]
    $blue_bianca_scene_lines=[]
    def BlueUnovaMomXtransceiver.pbMessage(line)
      $blue_x_messages << line
    end
    def BlueUnovaBiancaScene.pbMessage(line)
      $blue_bianca_scene_lines << line
    end
    receipts=[]
    File.binwrite(File.join(profile,"stage.txt"),"Xtransceiver blocked before the rivals")
    receipts << cross(scene,edges.fetch(path[0]))
    fire_mom_xtransceiver
    require!($bag.quantity(item)==0 && $blue_x_messages.empty? && BlueUnovaBiancaScene.progress.nil?,
             "mother granted the item before Cheren")
    receipts << cross(scene,edges.fetch(path[1]))
    File.binwrite(File.join(profile,"stage.txt"),"real starter and two rivals before Xtransceiver")
    $blue_gift_index=0
    fire_starter_gift
    p=$player.party.first
    require!(p && p.species==:SNIVY && p.level==5,"native starter gift not activated")
    p.level=50
    p.calc_stats
    p.heal
    p.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $blue_rival_expected=:OSHAWOTT
    fire_bianca_battle
    $blue_rival_expected=:TEPIG
    fire_cheren_battle
    state=BlueUnovaBiancaScene.progress
    require!($blue_rival_native_results==[["Bianca",1],["Cheren",1]] &&
             state[BlueUnovaFirstBianca::DONE]==true && state[BlueUnovaFirstCheren::DONE]==true &&
             !state.key?(BlueUnovaMomXtransceiver::DONE) && $bag.quantity(item)==0,
             "native rivals did not unlock precisely the handover")
    File.binwrite(File.join(profile,"stage.txt"),"first native Xtransceiver handover")
    receipts << cross(scene,edges.fetch(path[2]))
    fire_mom_xtransceiver
    require!($bag.quantity(item)==1 && state[BlueUnovaMomXtransceiver::DONE]==true &&
             $blue_x_messages==[BlueUnovaMomXtransceiver::MESSAGE],"mother did not grant exactly one key item")
    fire_mom_xtransceiver
    require!($bag.quantity(item)==1 && $blue_x_messages.size==1,"mother allowed immediate repeat")
    File.binwrite(File.join(profile,"stage.txt"),"Bianca home with actual restored item state")
    receipts << cross(scene,edges.fetch(path[3]))
    receipts << cross(scene,edges.fetch(path[4]))
    $PokemonGlobal,$bag=Marshal.load(Marshal.dump([$PokemonGlobal,$bag]))
    require!($bag.quantity(item)==1 && !BlueUnovaBiancaScene.completed?,"restored bag or prior visit drift")
    walk=fire_story_cue
    require!(walk>0 && $blue_bianca_scene_lines==BlueUnovaBiancaScene::LINES &&
             BlueUnovaBiancaScene.completed?,"real Xtransceiver did not unlock Bianca scene")
    receipts << cross(scene,edges.fetch(path[5]))
    receipts << cross(scene,edges.fetch(path[6]))
    fire_mom_xtransceiver
    require!($bag.quantity(item)==1 && $blue_x_messages.size==1 && BlueUnovaBiancaScene.completed? &&
             $PokemonGlobal.blue_unova_opening_qa==canal && Dir.empty?(saves),"item repeated, Canal changed, or save written")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    File.binwrite(File.join(profile,"bianca-native.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE"),"XTRANSCEIVER:1,BIANCA_VISIT:1,RIVALS:1:1"]+rows).join("\n"))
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
