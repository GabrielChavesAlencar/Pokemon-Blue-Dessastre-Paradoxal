module BlueUnovaWellspringPlasmaPartnerQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaWellspringPlasmaPartner

  def self.talk
    $game_player.turn_up
    QA.require!(QA.position==[4076,*EVENT::STAND] && $game_player.direction==8,"not facing Plasma from the approach tile")
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(1).starting,"route action did not start")
    interpreter=QA.start_interpreter(1)
    deadline=System.uptime+100
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected transfer or battle timeout")
      Graphics.update if interpreter.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-wellspring-partner-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-wellspring-partner-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4076) && ![4002,4035,4040,4048,4066,4078].any? { |n| infos.key?(n) },
                "wrong isolated map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4076,13,22]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    type=EVENT::TYPE
    unless GameData::TrainerType.exists?(type)
      GameData::TrainerType.register({id:type,real_name:"Plasma QA",gender:0,base_money:0,skill_level:32})
    end
    GameData::TrainerType.register({id:EVENT::ALLY,real_name:"Cheren QA",gender:0,base_money:0,skill_level:32})
    expected=[[:TEPIG,:BLAZE,%i[EMBER DEFENSECURL ODORSLEUTH]],
              [:OSHAWOTT,:TORRENT,%i[WATERGUN TAILWHIP WATERSPORT]],
              [:SNIVY,:OVERGROW,%i[TACKLE LEER VINEWHIP GROWTH]]]
    %w[SNIVY TEPIG OSHAWOTT].zip(expected).each do |starter,(species,ability,moves)|
      party=EVENT.ally_party(starter)
      actual=party.map { |m| [m.species,m.level,m.item_id,m.ability_id,m.moves.map(&:id),m.gender] }
      QA.require!(actual==[[species,14,:ORANBERRY,ability,moves,0],
          [:PURRLOIN,12,nil,:UNBURDEN,%i[SCRATCH GROWL ASSIST SANDATTACK],0]],"wrong BW1 partner party")
    end
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Plasma battle did not finish" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(idx,*); @battle.allOtherSideBattlers(idx).first&.index || -1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_unova_wellspring_partner_results=[]
    $blue_unova_wellspring_partner_topology=[]
    $blue_unova_wellspring_partner_loss_profile=false
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      def prepare_battle(battle)
        result=super
        raise "not a native 2v2" unless battle.sideSizes==[2,2] && battle.player.map(&:name).last=="Cheren" &&
          battle.opponent.map(&:id)==[42081,42082] && battle.party1starts==[0,1] && battle.party2starts==[0,1]
        $blue_unova_wellspring_partner_topology << battle.sideSizes.dup
        result
      end
    end)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        actual=args.flat_map { |foe| foe.party.map { |m| [m.species,m.level,m.item_id,m.moves.map(&:id)] } }
        raise "wrong BW1 pair" unless args.length==2 && args[0]!=args[1] &&
          actual==BlueUnovaWellspringContract.opponents(:plasma_partner_double) &&
          args.all? { |foe| foe.party.first.ability_id==:RUNAWAY && foe.party.first.gender==0 }
        if $blue_unova_wellspring_partner_loss_profile
          # Disposable fixture: injuries make the real 2v2 lose deterministically,
          # without changing levels, rosters, moves, trainer decisions or battle result.
          $PokemonGlobal.partner.fetch(3).each do |mon|
            mon.hp=1
            mon.status=:POISON
          end
        end
        decision=super
        $blue_unova_wellspring_partner_results<<decision
        decision
      end
    end)
    def BlueUnovaWellspringPlasmaPartner.pbMessage(*); end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    marks=[BlueUnovaFennelFollowup::RESCUED,BlueUnovaFennelFollowup::GEAR_DELIVERED]
    events=state.fetch("field_events")
    $player.party.replace([Pokemon.new(:SNIVY,20)])
    path=QA.path_to(EVENT::STAND)
    QA.require!(path.length>=14,"unexpected approach")
    path.each { |d| QA.step(d) }
    talk
    QA.require!($blue_unova_wellspring_partner_results.empty?,"started before Trio")
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO"),"failed to set Trio control")
    marks << EVENT::PREVIOUS
    events["UNOVA"]=marks.dup
    talk
    QA.require!($blue_unova_wellspring_partner_results.empty?,"started before solo victory")
    marks << EVENT::SOLO
    events["UNOVA"]=marks.dup
    state["current"]="KANTO"
    talk
    QA.require!($blue_unova_wellspring_partner_results.empty?,"started outside Unova")
    state["current"]="UNOVA"
    original_partner=[EVENT::ALLY,"Existing QA companion",7,[]]
    $PokemonGlobal.partner=original_partner
    talk
    QA.require!($blue_unova_wellspring_partner_results.empty? && $PokemonGlobal.partner.equal?(original_partner),
                "replaced a different partner")
    $PokemonGlobal.partner=nil
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    weak.status=:POISON
    $player.party.replace([weak])
    $blue_unova_wellspring_partner_loss_profile=true
    talk
    $blue_unova_wellspring_partner_loss_profile=false
    QA.require!($blue_unova_wellspring_partner_results==[2] && $blue_unova_wellspring_partner_topology==[[2,2]] &&
      events["UNOVA"]==marks && $PokemonGlobal.partner.nil?,"loss awarded progress or leaked partner")
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    talk
    QA.require!($blue_unova_wellspring_partner_results==[2,1] && $blue_unova_wellspring_partner_topology==[[2,2],[2,2]] &&
      events["UNOVA"]==marks+[EVENT::DONE] && $PokemonGlobal.partner.nil?,"victory or partner cleanup missing")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk
    persisted=$PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")
    QA.require!($blue_unova_wellspring_partner_results==[2,1] && persisted==marks+[EVENT::DONE] && Dir.empty?(saves),
                "round trip replayed an earned battle or wrote a save")
    QA.require!($game_map.events.size==1 &&
      !persisted.include?("WELLSPRING_RETURN_COMPLETE"),"later sequence was credited by mistake")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:2v2:4:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaWellspringPlasmaNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaWellspringPlasmaNoModal)
  PluginManager.runPlugins
  BlueUnovaWellspringPlasmaPartnerQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
