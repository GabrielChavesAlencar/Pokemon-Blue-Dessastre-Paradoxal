module BlueUnovaNimbasaElesaQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaNimbasaElesa

  def self.talk
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(1).starting,"Elesa action missing")
    it=QA.start_interpreter(1)
    deadline=System.uptime+110
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected transfer or battle timeout")
      Graphics.update if it.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-coaster-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-coaster-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4039) && ![4010,4035,4040,4044,4065].any? { |n| infos.key?(n) },
                "wrong isolated gym fixture")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4039,*EVENT::STAND]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    GameData::TrainerType.register({id:EVENT::TYPE,real_name:"Elesa QA",gender:1,base_money:0,skill_level:32})
    stock_ids=%i[TM72 TM072 TM048 TM43]
    read_stock=-> { stock_ids.map { |id| x=GameData::Item.get(id); [x.move,x.field_use] } }
    stock=read_stock.call
    QA.require!(stock==[[:AVALANCHE,5],[:ELECTROBALL,5],[:VOLTSWITCH,5],[:VOLTSWITCH,5]] &&
      !GameData::Item.exists?(EVENT::ITEM),"stock TR source differs")
    GameData::Item.register({id:EVENT::ITEM,real_name:"TM de Unova - Volt Switch",pocket:9,price:0,
      field_use:3,move: :VOLTSWITCH,consumable:false,real_description:"TM regional de QA."})
    item=GameData::Item.get(EVENT::ITEM)
    QA.require!(item.is_TM? && item.move==:VOLTSWITCH,"wrong Unova Volt Switch reward")
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "library battle timed out" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_elesa_results=[]
    $blue_elesa_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        actual=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        raise "wrong Elesa BW1 party" unless foe.name=="Elesa" &&
          actual==BlueUnovaNimbasaBW1::PARTIES[:elesa] && foe.party.all? { |m| m.item_id.nil? }
        decision=super
        $blue_elesa_results << decision
        decision
      end
    end)
    def BlueUnovaNimbasaElesa.pbMessage(line); $blue_elesa_lines << line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","INSECT"),"could not prepare Insect")
    achievements=-> { BlueRegions.local_achievements($PokemonGlobal.blue_regions,"UNOVA") }
    crystals=-> { BlueRegions.crystal_total($PokemonGlobal.blue_regions,0) }
    before=crystals.call
    events=state.fetch("field_events")
    pre=[BlueUnovaNimbasaCoaster::READY]
    events["UNOVA"]=pre.dup
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:ICEBEAM)])
    $player.party.replace([strong])
    talk
    QA.require!($blue_elesa_results.empty? && !achievements.call.include?("BOLT") &&
      $bag.quantity(EVENT::ITEM)==0,"direct platform entry bypassed the coaster checks")
    pre+=BlueUnovaNimbasaCoaster::MARKS.values+
      BlueUnovaNimbasaBW1::GYM_TRAINERS.keys.map { |key| BlueUnovaNimbasaCoasterTrainers.flag(key) }
    events["UNOVA"]=pre.dup
    state["current"]="KANTO"
    talk
    QA.require!($blue_elesa_results.empty?,"Elesa started outside Unova")
    state["current"]="UNOVA"
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    talk
    QA.require!($blue_elesa_results==[2] && events["UNOVA"]==pre && crystals.call==before,
      "badge or crystal granted after defeat")
    $player.party.replace([strong])
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,qty=1)
        return false if item==:UNOVA_QA_TM_VOLT_SWITCH && $blue_elesa_refuse_item
        super
      end
    end)
    $blue_elesa_refuse_item=true
    talk
    $blue_elesa_refuse_item=false
    QA.require!($blue_elesa_results==[2,1] && achievements.call.count("BOLT")==1 &&
      crystals.call==before+1 && events["UNOVA"]==pre+[EVENT::WON] && $bag.quantity(EVENT::ITEM)==0,
      "real win or pending reward not recorded")
    talk
    QA.require!($blue_elesa_results==[2,1] && events["UNOVA"]==pre+[EVENT::WON,EVENT::PAID] &&
      $bag.quantity(EVENT::ITEM)==1 && $blue_elesa_lines.size==1,"pending reward failed or forced a rematch")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk
    QA.require!($blue_elesa_results==[2,1] && achievements.call.count("BOLT")==1 && crystals.call==before+1 &&
      $bag.quantity(EVENT::ITEM)==1 && $blue_elesa_lines.size==1 && Dir.empty?(saves) &&
      read_stock.call==stock,"replay duplicated rewards or changed stock TMs")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:1:1:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNimbasaElesaNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNimbasaElesaNoModal)
  PluginManager.runPlugins
  BlueUnovaNimbasaElesaQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
