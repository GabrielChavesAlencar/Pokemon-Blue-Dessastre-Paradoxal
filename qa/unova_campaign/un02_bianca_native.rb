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
    require!(infos.is_a?(Hash) && infos.size==215 && infos.key?(4000) && !infos.key?(4047) && !File.file?("Data/Map4047.rxdata"),"Cheren fixture index drift")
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
    baseline=Marshal.dump([$PokemonGlobal,$player,$PokemonStorage])
    initial_money=$player.money
    receipts=[]
    expected_map={"SNIVY"=>:TEPIG,"TEPIG"=>:OSHAWOTT,"OSHAWOTT"=>:SNIVY}
    require!(BlueUnovaFirstCheren::COUNTER==expected_map,"wrong BW1 opponent mapping")
    [
      [0,:SNIVY,:TEPIG,2],
      [1,:TEPIG,:OSHAWOTT,1],
      [2,:OSHAWOTT,:SNIVY,1]
    ].each do |index,starter,opp,decision|
      $PokemonGlobal,$player,$PokemonStorage=Marshal.load(baseline)
      $blue_gift_index=index
      File.binwrite(File.join(profile,"stage.txt"),"Cheren native #{starter} outcome #{decision}")
      fire_starter_gift
      p=$player.party.first
      require!($player.party.size==1 && p && p.species==starter && p.level==5,"native gift failed before Cheren")
      count=$blue_rival_native_results.size
      if index==0
        p.level=1
        p.calc_stats
        p.moves.replace([Pokemon::Move.new(:SPLASH)])
        p.hp=1
        before=Marshal.dump(p)
        fire_cheren_battle
        require!($blue_rival_native_results.empty? && $blue_cheren_messages.empty? && Marshal.dump(p)==before,
                 "Cheren challenged or healed before Bianca")
        $blue_rival_expected=:OSHAWOTT
        fire_bianca_battle
        require!($blue_rival_native_results==[["Bianca",2]] &&
                 BlueUnovaBiancaScene.progress[BlueUnovaFirstBianca::DONE]==true,
                 "the real Bianca loss did not unlock the rival sequence")
        # Do not heal, replace or otherwise change the player after the real Bianca loss.
        count+=1
      else
        # Isolate the two additional Cheren teams without replaying Bianca's already proven branches.
        BlueUnovaBiancaScene.progress[BlueUnovaFirstBianca::DONE]=true
        p.level=50
        p.calc_stats
        p.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
        p.hp=1
        p.status=:POISON
      end
      $blue_rival_expected=opp
      fire_cheren_battle
      expected={BlueUnovaStarterGift::DONE=>true,BlueUnovaStarterGift::SPECIES_KEY=>starter.to_s,
                BlueUnovaFirstBianca::DONE=>true,BlueUnovaFirstCheren::DONE=>true}
      require!($blue_rival_native_results.size==count+1 && $blue_rival_native_results.last==["Cheren",decision] &&
               BlueUnovaBiancaScene.progress==expected && position==[4000,12,6],
               "unexpected Cheren result, progress or landing")
      require!($player.money==initial_money && $player.party.size==1 && $player.party.first.species==starter,
               "Cheren replaced the party or changed money")
      if index==0
        receipts << cross(scene,edges.fetch(path[0]))
        receipts << cross(scene,edges.fetch(path[1]))
      end
      $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
      no_heal=Marshal.dump($player.party)
      fire_cheren_battle
      require!($blue_rival_native_results.size==count+1 && BlueUnovaBiancaScene.progress==expected &&
               $PokemonGlobal.blue_unova_opening_qa==canal && Marshal.dump($player.party)==no_heal,
               "Cheren repeated battle/heal or changed Canal")
    end
    require!($blue_rival_native_results==[["Bianca",2],["Cheren",2],["Cheren",1],["Cheren",1]] &&
             $blue_rival_native_rosters==4 && $blue_cheren_messages==[BlueUnovaFirstCheren::CHALLENGE]*3 &&
             Dir.empty?(saves),"incomplete actual rival proof or save written")
    rows=receipts.map { |r| [r.fetch("from"),*r.fetch("to"),r.fetch("steps")].join(",") }
    results=$blue_rival_native_results.map { |name,outcome| "#{name}:#{outcome}" }.join(",")
    File.binwrite(File.join(profile,"bianca-native.txt"),
      ([ENV.fetch("BLUE_MAPID_NONCE"),results]+rows).join("\n"))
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
