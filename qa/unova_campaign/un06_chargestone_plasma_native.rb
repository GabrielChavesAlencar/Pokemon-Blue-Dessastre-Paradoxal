module BlueUnovaChargestoneSublevelsGate
  def self.open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4014 || !$game_player ||
      [$game_player.x,$game_player.y]!=[21,6]
    s=BlueUnovaFennelCut.regional_state
    return false unless s && BlueRegions.local_achievements(s,"UNOVA").include?("QUAKE")
    marks=s.fetch("field_events").fetch("UNOVA",[])
    ["CHARGESTONE_TRIAD_N_WARNING","CHARGESTONE_JUNIPER_LUCKY_EGG","CHARGESTONE_FIRST_CRYSTAL_MOVED"].all? { |m| marks.include?(m) }
  end
end

module BlueUnovaChargestonePlasmaQA
  QA=BlueMapIDComposedQA
  F=BlueUnovaChargestonePlasma
  E=[
    [2,[21,6],4014,[47,25]],[4,[51,8],4014,[13,50]],[5,[13,51],4014,[51,9]],
    [4,[51,8],4014,[13,50]],[6,[31,39],4014,[61,10]],[3,[48,26],4014,[21,7]],
    [1,[19,29],4051,[21,1]]
  ].map { |id,pos,dst,arrival|
    {"source"=>4014,"event"=>id,"threshold"=>pos,"destination"=>dst,"arrival"=>arrival}.freeze
  }.freeze

  def self.try_closed
    gate=E.first
    QA.start_door(gate)
    i=QA.start_interpreter(gate.fetch("event"))
    up=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<up,"sublevel before opening events")
      Graphics.update if i.running?
    end
    QA.require!(QA.position==[4014,21,6],"closed stair moved player")
    QA.step(2)
  end

  def self.talk(k)
    at=F::POS.fetch(k)
    id=7+F::POS.keys.index(k)
    QA.path_to(at).each { |direction| QA.step(direction) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"BW1 recruit could not be faced")
    interpreter=QA.start_interpreter(id)
    deadline=System.uptime+120
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"recruit unexpectedly transferred or stalled")
      Graphics.update if interpreter.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-chargestone-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-chargestone-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4014,4051].all? { |id| infos.key?(id) } &&
      ![4019,4032,4040,4052].any? { |id| infos.key?(id) },"sublevel proof mounted unrelated maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4014,19,7]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"failed to prepare Quake")
    flags=state.fetch("field_events")
    flags["UNOVA"]=["CHARGESTONE_TRIAD_N_WARNING","CHARGESTONE_JUNIPER_LUCKY_EGG"]
    try_closed
    flags["UNOVA"] += ["CHARGESTONE_FIRST_CRYSTAL_MOVED"]
    state["current"]="KANTO"
    try_closed
    state["current"]="UNOVA"
    steps=[QA.cross(scene,E[0])]
    F::TYPES.each_with_index do |(_key,type),gender|
      GameData::TrainerType.register({id:type,real_name:"Team Plasma QA",gender:gender,base_money:0,skill_level:32})
    end
    F::POS.keys.each do |key|
      npc=F.opponent(key)
      rows=npc.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
      QA.require!(rows==BlueUnovaChargestonePlasmaInventory::TEAMS.fetch(key),"BW1 team did not compile")
    end
    kind=Class.new(Battle::Scene) do
      def pbDisplayMessage(*); end
      def pbDisplayPausedMessage(*); end
      def pbDisplayBriefMessage(*); end
      def pbDisplayConfirmMessage(*); false; end
      def pbCommandMenu(*)
        @rounds=(@rounds || 0)+1
        raise "Chargestone grunt battle exceeded turn guard" if @rounds>18
        0
      end
      def pbFightMenu(*); raise "move refused" unless yield(0); end
      def pbChooseTarget(*); 1; end
    end
    BattleCreationHelperMethods.singleton_class.prepend(Module.new do
      define_method(:create_battle_scene){kind.new}
    end)
    $charged_b1_results=[]
    TrainerBattle.singleton_class.prepend(Module.new do
      def start_core(*args)
        foe=args.fetch(0)
        rows=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
        m=BlueUnovaChargestonePlasmaInventory::TEAMS
        key=m.keys.find { |k| m[k]==rows }
        raise "unknown Chargestone opponent" unless foe.name=="Equipe Plasma" && key
        result=super
        $charged_b1_results<<[key,result]
        result
      end
    end)
    state["current"]="KANTO"
    talk(:mixed_men)
    QA.require!($charged_b1_results.empty?,"other region borrowed a Chargestone battle")
    state["current"]="UNOVA"
    weak=Pokemon.new(:MAGIKARP,2)
    weak.hp=1
    weak.moves.replace([Pokemon::Move.new(:SPLASH)])
    $player.party.replace([weak])
    talk(:mixed_men)
    QA.require!($charged_b1_results==[[:mixed_men,2]] && !flags["UNOVA"].include?(F.mark(:mixed_men)),
      "defeat counted as a lower-floor victory")
    order=[:pair_women,:mixed_men,:watchog_lead,:trubbish_trio,:lone_liepard,:sandile_lead,:lone_scraggy]
    order.each do |key|
      good=Pokemon.new(:LAPRAS,96)
      good.moves.replace([Pokemon::Move.new(:SURF)])
      $player.party.replace([good])
      talk(key)
      QA.require!($charged_b1_results.last==[key,1] && flags["UNOVA"].include?(F.mark(key)),
        "real lower-floor victory absent")
    end
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk(:mixed_men)
    QA.require!($charged_b1_results==[[:mixed_men,2]]+order.map { |k| [k,1] } &&
      $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA").grep(/^CHARGESTONE_B1F_/).size==7,
      "the seven BW1 encounters didn't persist locally")
    [1,4,5,6].each { |idx| steps<<QA.cross(scene,E[idx]) }
    QA.require!(steps.size==5 && QA.position==[4051,21,1] &&
      (Dir.children(saves)-["Game.rxdata"]).empty?,"bad sublevel return or unexpected save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:1:1:1:1:1:1|5|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaChargestoneSublevelsNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaChargestoneSublevelsNoModal)
  PluginManager.runPlugins
  BlueUnovaChargestonePlasmaQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
