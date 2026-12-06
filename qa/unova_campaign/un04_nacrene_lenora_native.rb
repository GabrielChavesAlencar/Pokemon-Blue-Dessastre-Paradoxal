module BlueUnovaNacreneLenoraQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaNacreneLenora
  LIB=BlueUnovaNacreneLibrary

  def self.talk
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(1).starting,"Lenora action missing")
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
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-lenora-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-lenora-regions.rb",Dir.pwd)
    Game_Map.prepend(LIB::MapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4036) && ![4035,4037,4040,4044,4048].any? { |n| infos.key?(n) },
                "wrong isolated gym fixture")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4036,*EVENT::STAND]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    GameData::TrainerType.register({id:EVENT::TYPE,real_name:"Lenora QA",gender:1,base_money:0,skill_level:32})
    original_tms=%i[TM67 TM067].map { |id| GameData::Item.get(id).move }
    QA.require!(original_tms==%i[RECYCLE FIREPUNCH] && !GameData::Item.exists?(EVENT::ITEM) &&
      GameData::Move.exists?(:RETALIATE),"stock TM catalog differs from evidence")
    GameData::Item.register({id:EVENT::ITEM,real_name:"TM de Unova - Retaliate",pocket:9,price:0,
                            field_use:3,move: :RETALIATE,consumable:false,real_description:"TM regional de QA."})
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
    $blue_lenora_results=[]
    $blue_lenora_lines=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        actual=foe.party.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }
        raise "wrong Lenora BW1 party" unless foe.name=="Lenora" &&
          actual==BlueUnovaNacreneContract::PARTIES[:lenora] && foe.party.all? { |m| m.gender==1 && m.item_id.nil? }
        decision=super
        $blue_lenora_results << decision
        decision
      end
    end)
    def BlueUnovaNacreneLenora.pbMessage(line); $blue_lenora_lines << line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO"),"could not prepare Trio")
    achievements=-> { BlueRegions.local_achievements($PokemonGlobal.blue_regions,"UNOVA") }
    crystals=-> { BlueRegions.crystal_total($PokemonGlobal.blue_regions,0) }
    before=crystals.call
    events=state.fetch("field_events")
    pre=[LIB::N_DONE,LIB::HAWES]
    events["UNOVA"]=pre.dup
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    talk
    QA.require!($blue_lenora_results.empty? && !achievements.call.include?("BASIC") &&
      $bag.quantity(EVENT::ITEM)==0,"direct room entry bypassed the library")
    pre+=LIB::STEPS.map { |step| LIB.flag(step) }
    events["UNOVA"]=pre.dup
    QA.require!(LIB.restore($game_map),"could not reopen shelf via existing progression")
    state["current"]="KANTO"
    talk
    QA.require!($blue_lenora_results.empty?,"Lenora started outside Unova")
    state["current"]="UNOVA"
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    talk
    QA.require!($blue_lenora_results==[2] && events["UNOVA"]==pre && crystals.call==before,
      "badge or crystal granted after defeat")
    $player.party.replace([strong])
    $bag.singleton_class.prepend(Module.new do
      def add_all(item,qty=1)
        return false if item==:UNOVA_QA_TM_RETALIATE && $blue_lenora_refuse_item
        super
      end
    end)
    $blue_lenora_refuse_item=true
    talk
    $blue_lenora_refuse_item=false
    QA.require!($blue_lenora_results==[2,1] && achievements.call.count("BASIC")==1 &&
      crystals.call==before+1 && events["UNOVA"]==pre+[EVENT::WON] && $bag.quantity(EVENT::ITEM)==0,
      "real win or pending reward not recorded")
    talk
    QA.require!($blue_lenora_results==[2,1] && events["UNOVA"]==pre+[EVENT::WON,EVENT::PAID] &&
      $bag.quantity(EVENT::ITEM)==1 && $blue_lenora_lines.size==1,"pending reward failed or forced a rematch")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk
    QA.require!($blue_lenora_results==[2,1] && achievements.call.count("BASIC")==1 && crystals.call==before+1 &&
      $bag.quantity(EVENT::ITEM)==1 && $blue_lenora_lines.size==1 && Dir.empty?(saves) &&
      %i[TM67 TM067].map { |id| GameData::Item.get(id).move }==original_tms,"replay duplicated rewards or changed stock TMs")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:1:1:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNacreneLenoraNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNacreneLenoraNoModal)
  PluginManager.runPlugins
  BlueUnovaNacreneLenoraQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
