module BlueUnovaNimbasaDaycareQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaNimbasaDaycare

  def self.talk(id,point)
    QA.path_to(point).each { |direction| QA.step(direction) }
    $game_player.turn_up
    QA.require!(QA.position==[4038,*point] && $game_player.direction==8,"not facing assigned actor from the approach tile")
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"route action did not start")
    interpreter=QA.start_interpreter(id)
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
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-daycare-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-daycare-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4038) && ![4010,4011,4035,4039,4040,4044,4050].any? { |n| infos.key?(n) },
                "wrong isolated map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4038,21,36]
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
    battle_scene=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Day-Care rescue battle did not finish" if @rounds>24
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { battle_scene.new }
    end)
    $blue_nimbasa_daycare_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args[0]
        actual=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        raise "wrong BW1 daycare party" unless foe.name=="Recruta Plasma" &&
          actual==BlueUnovaNimbasaBW1::PARTIES[:daycare_plasma] && foe.party.all? { |m| m.item_id.nil? }
        decision=super
        $blue_nimbasa_daycare_results<<decision
        decision
      end
    end)
    def BlueUnovaNimbasaDaycare.pbMessage(*); end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","INSECT") && GameData::Item.exists?(EVENT::ITEM),"fixture badge or Bike unavailable")
    events=state.fetch("field_events")
    $player.party.replace([Pokemon.new(:SNIVY,20)])
    talk(1,[21,31])
    QA.require!($blue_nimbasa_daycare_results.empty?,"Plasma before Juniper's gate scene")
    marks=[EVENT::ARRIVED]
    events["UNOVA"]=marks.dup
    talk(2,[23,32])
    QA.require!($bag.quantity(EVENT::ITEM)==0 && events["UNOVA"]==marks,"Bike before rescue")
    weak=Pokemon.new(:MAGIKARP,2)
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    weak.hp=1
    $player.party.replace([weak])
    talk(1,[21,31])
    QA.require!($blue_nimbasa_daycare_results==[2] && events["UNOVA"]==marks && $bag.quantity(EVENT::ITEM)==0,
      "defeat gave progress or Bike")
    strong=Pokemon.new(:SNIVY,95)
    strong.moves.replace([Pokemon::Move.new(:BRICKBREAK)])
    $player.party.replace([strong])
    talk(1,[21,31])
    QA.require!($blue_nimbasa_daycare_results==[2,1] && events["UNOVA"]==marks+[EVENT::PLASMA] &&
      $bag.quantity(EVENT::ITEM)==0,"real rescue missing or prize granted by wrong actor")
    state["current"]="KANTO"
    talk(2,[23,32])
    QA.require!($bag.quantity(EVENT::ITEM)==0,"prize granted in wrong region")
    state["current"]="UNOVA"
    talk(2,[23,32])
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk(1,[21,31])
    talk(2,[23,32])
    QA.require!($blue_nimbasa_daycare_results==[2,1] && $bag.quantity(EVENT::ITEM)==1 &&
      $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")==marks+[EVENT::PLASMA,EVENT::BIKE] &&
      Dir.empty?(saves) && [2,4,6,8].none? { |d| $game_map.passableStrict?(0,13,d) },"replay, Route 5 or stock Bike behavior changed")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:1:3")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNimbasaDaycareNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNimbasaDaycareNoModal)
  PluginManager.runPlugins
  BlueUnovaNimbasaDaycareQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
