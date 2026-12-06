module BlueUnovaRoute5AlderQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaRoute5Alder

  def self.talk(id,point)
    QA.path_to(point).each { |direction| QA.step(direction) }
    $game_player.turn_up
    QA.require!(QA.position==[4050,*point] && $game_player.direction==8,"wrong Alder scene tile")
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"Alder action did not start")
    interpreter=QA.start_interpreter(id)
    deadline=System.uptime+120
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Alder scene transferred or stalled")
      Graphics.update if interpreter.running?
    end
  end

  def self.rows(party)
    party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already installed" if defined?(BlueRegions) || defined?(BlueRegionData)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-r5-alder-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-r5-alder-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4050) && ![4015,4019,4020,4021,4038,4040].any? { |n| infos.key?(n) },
                "Alder QA must be confined to Route 5")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4050,38,13]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    [EVENT::ALLY_TYPE,EVENT::FOE_TYPES.fetch(:sarah),EVENT::FOE_TYPES.fetch(:billy)].each_with_index do |type,i|
      GameData::TrainerType.register({id:type,real_name:"Route 5 QA",gender:(i==1 ? 1 : 0),base_money:0,skill_level:32}) unless GameData::TrainerType.exists?(type)
    end
    QA.require!(GameData::TrainerType.back_sprite_filename(EVENT::ALLY_TYPE),"Cheren back sprite not available to the native animation")
    %i[SNIVY TEPIG OSHAWOTT].each do |choice|
      ally=EVENT.make("Cheren",EVENT::ALLY_TYPE,BlueUnovaRoute5BW1.partner(choice))
      QA.require!(rows(ally.party)==BlueUnovaRoute5BW1.partner(choice),"wrong ally party")
    end
    type=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Alder double battle did not finish" if @rounds>12
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*)
        @battle.battlers.compact.find { |b| b.index.odd? && !b.fainted? }.index
      end
      def pbStartBattle(battle)
        raise "not an actual 2v2 battle" unless battle.pbSideSize(0)==2 && battle.pbSideSize(1)==2
        super
      end
    end
    $blue_alder_native=[]
    $blue_alder_lines=[]
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene) { type.new }
      def set_up_player_trainers(*args)
        setup=super
        p,_,party,starts=setup
        qa=BlueUnovaRoute5AlderQA
        raise "Cheren not placed next to player" unless p.size==2 && p.fetch(1).name=="Cheren" &&
          starts==[0,1] && qa.rows(party[1..-1])==BlueUnovaRoute5BW1.partner(:SNIVY)
        setup
      end
    end)
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*foes)
        expected=BlueUnovaRoute5BW1::OPPONENTS.values
        raise "incorrect Sarah/Billy setup" unless foes.map(&:name)==["Sarah","Billy"] &&
          foes.map { |foe| BlueUnovaRoute5AlderQA.rows(foe.party).first }==expected &&
          $PokemonGlobal.partner[1]=="Cheren"
        result=super
        $blue_alder_native<<result
        result
      end
    end)
    def BlueUnovaRoute5Alder.pbMessage(line); $blue_alder_lines<<line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY"})
    events=state.fetch("field_events")
    arrived=["NIMBASA_ELESA_DEFEATED"]
    events["UNOVA"]=arrived.dup
    QA.require!(BlueRegions.award(state,"UNOVA","BOLT"),"could not prepare Bolt")
    strong=Pokemon.new(:STARMIE,95)
    strong.moves.replace([Pokemon::Move.new(:THUNDERBOLT)])
    $player.party.replace([strong])
    talk(1,EVENT::ALDER_STAND)
    QA.require!($blue_alder_lines.empty?,"introduced before Cheren rival")
    arrived<<BlueUnovaR5Cheren::DONE
    events["UNOVA"]=arrived.dup
    talk(2,EVENT::FIGHT_STAND)
    QA.require!($blue_alder_native.empty?,"started before Alder introduction")
    state["current"]="KANTO"
    talk(1,EVENT::ALDER_STAND)
    QA.require!($blue_alder_lines.empty?,"introduced outside Unova")
    state["current"]="UNOVA"
    talk(1,EVENT::ALDER_STAND)
    QA.require!($blue_alder_lines.length==1 && events["UNOVA"]==arrived+[EVENT::INTRO],"wrong introduction")
    existing=[:QA_SENTINEL,"existing ally",1,[]]
    $PokemonGlobal.partner=existing
    talk(2,EVENT::FIGHT_STAND)
    QA.require!($blue_alder_native.empty? && $PokemonGlobal.partner.equal?(existing),"foreign partner disturbed")
    $PokemonGlobal.partner=nil
    talk(2,EVENT::FIGHT_STAND)
    QA.require!($blue_alder_native==[1] && !$PokemonGlobal.partner &&
      events["UNOVA"]==arrived+[EVENT::INTRO,EVENT::DONE],"missing native 2v2 victory or partner leak")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk(3,EVENT::SECOND_STAND)
    talk(1,EVENT::ALDER_STAND)
    QA.require!($blue_alder_native==[1] && $blue_alder_lines.length==1 && Dir.empty?(saves) &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(0,13,d) },"replay, save or drawbridge opened")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1:2:2:3:4")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRoute5AlderNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRoute5AlderNoModal)
  PluginManager.runPlugins
  BlueUnovaRoute5AlderQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
