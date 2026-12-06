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

module BlueUnovaChargestoneSublevelsQA
  QA=BlueMapIDComposedQA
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
    witness=[]
    E.first(5).each { |d| witness<<QA.cross(scene,d) }
    QA.require!(QA.position==[4014,61,10] && $game_map.events.size==6,
      "extra encounters or wrong east landing")
    flags["UNOVA"]=[]
    E.last(2).each { |d| witness<<QA.cross(scene,d) }
    QA.require!(witness.size==7 && witness.all? { |rec| rec.fetch("steps")>0 } &&
      QA.position==[4051,21,1] && Dir.empty?(saves),"trapped on return or unexpected native save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n7:2")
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
  BlueUnovaChargestoneSublevelsQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
