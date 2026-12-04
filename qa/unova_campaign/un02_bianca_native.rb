module BlueMapIDComposedQA
  class BiancaTestScene < Battle::Scene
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
      raise "wrong native Bianca roster: #{team.inspect}" unless team==[[$blue_bianca_expected,5]]
      $blue_bianca_native_rosters+=1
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
    require!(infos.is_a?(Hash) && infos.size==215 && infos.key?(4000) && !infos.key?(4047) && !File.file?("Data/Map4047.rxdata"),"Bianca fixture index drift")
    edges=cfg.fetch("edges").to_h { |e| [e.values_at("source","destination"),e] }
    path=[[4000,4001],[4001,4000]]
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
    require!(GameData::TrainerType.exists?(:UNOVAIAN_B1W1_BIANCA),"compiled BW1 Bianca trainer type missing")
    $blue_bianca_native_rosters=0
    $blue_bianca_native_results=[]
    $blue_bianca_messages=[]
    $blue_bianca_gift_index=nil
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      def create_battle_scene; BlueMapIDComposedQA::BiancaTestScene.new; end
    end)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        raise "wrong focused challenger" unless args.size==1 && args[0].name=="Bianca" &&
                                                   args[0].trainer_type==:UNOVAIAN_B1W1_BIANCA
        outcome=super
        $blue_bianca_native_results << outcome
        outcome
      end
    end)
    def BlueUnovaFirstBianca.pbMessage(line)
      $blue_bianca_messages << line
    end
    def BlueUnovaStarterGift.pbMessage(_prompt,_choices,_default)
      $blue_bianca_gift_index
    end
    baseline=Marshal.dump([$PokemonGlobal,$player,$PokemonStorage])
    initial_money=$player.money
    $player.party.replace([Pokemon.new(:PATRAT,2)])
    File.binwrite(File.join(profile,"stage.txt"),"Bianca blocked before starter gift")
    fire_bianca_battle
    require!($blue_bianca_native_results.empty? && $blue_bianca_messages.empty? &&
             BlueUnovaBiancaScene.progress.nil?,"Bianca challenged before the gift")
    receipts=[]
    expected_map={"SNIVY"=>:OSHAWOTT,"TEPIG"=>:SNIVY,"OSHAWOTT"=>:TEPIG}
    require!(BlueUnovaFirstBianca::COUNTER==expected_map,"wrong BW1 opponent mapping")
    [
      [0,:SNIVY,:OSHAWOTT,2],
      [1,:TEPIG,:SNIVY,1],
      [2,:OSHAWOTT,:TEPIG,1]
    ].each do |index,starter,opp,decision|
      $PokemonGlobal,$player,$PokemonStorage=Marshal.load(baseline)
      $blue_bianca_gift_index=index
      $blue_bianca_expected=opp
      File.binwrite(File.join(profile,"stage.txt"),"Bianca native #{starter} outcome #{decision}")
      fire_starter_gift
      p=$player.party.first
      require!($player.party.size==1 && p && p.species==starter && p.level==5,"native gift failed before Bianca")
      if decision==2
        p.moves.replace([Pokemon::Move.new(:SPLASH)])
        p.hp=1
      else
        p.level=50
        p.calc_stats
        p.heal
        p.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
      end
      count=$blue_bianca_native_results.size
      fire_bianca_battle
      expected={BlueUnovaStarterGift::DONE=>true,BlueUnovaStarterGift::SPECIES_KEY=>starter.to_s,BlueUnovaFirstBianca::DONE=>true}
      require!($blue_bianca_native_results.size==count+1 && $blue_bianca_native_results.last==decision &&
               BlueUnovaBiancaScene.progress==expected && position==[4000,10,6],
               "unexpected actual result, progress or landing")
      require!($player.money==initial_money && $player.party.size==1 && $player.party.first.species==starter,
               "Bianca replaced the party or changed money")
      if index==0
        receipts << cross(scene,edges.fetch(path[0]))
        receipts << cross(scene,edges.fetch(path[1]))
      end
      $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
      # Ensure the one-shot guard is tested even if a lost battle left no able Pokémon.
      $player.party.first.heal
      fire_bianca_battle
      require!($blue_bianca_native_results.size==count+1 && BlueUnovaBiancaScene.progress==expected &&
               $PokemonGlobal.blue_unova_opening_qa==canal,"Bianca repeated or changed Canal")
    end
    require!($blue_bianca_native_results==[2,1,1] && $blue_bianca_native_rosters==3 &&
             $blue_bianca_messages==[BlueUnovaFirstBianca::CHALLENGE]*3 && Dir.empty?(saves),"incomplete native proof or save written")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    File.binwrite(File.join(profile,"bianca-native.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE"),$blue_bianca_native_results.join(",")]+rows).join("\n"))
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
