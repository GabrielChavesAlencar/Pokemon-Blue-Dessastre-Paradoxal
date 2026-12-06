module BlueUnovaColdGateQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaDriftveilColdGate
  IN={"source"=>4019,"event"=>1,"threshold"=>[15,31],"destination"=>4015,"arrival"=>[17,27]}.freeze
  OUT={"source"=>4015,"event"=>1,"threshold"=>[17,28],"destination"=>4019,"arrival"=>[15,30]}.freeze
  CONFIRM={"source"=>4015,"event"=>2,"threshold"=>[17,27]}.freeze

  def self.run_event(id)
    i=QA.start_interpreter(id)
    deadline=System.uptime+3
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected transfer or stuck dock actor")
      Graphics.update if i.running?
    end
  end
  def self.ask
    QA.path_to(EVENT::CLAY_STAND).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(2).starting,"Clay didn't react")
    run_event(2)
  end
  def self.closed
    QA.start_door(IN)
    run_event(1)
    QA.require!(QA.position==[4019,*EVENT::CITY_DOOR],"closed Cold Storage moved player")
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-driftveil-storage-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-driftveil-storage-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4015,4019].all? { |id| infos.key?(id) } &&
      ![4020,4021,4038,4040,4050].any? { |id| infos.key?(id) },"unexpected temporary maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4019,40,14]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    $blue_cold_gate_lines=[]
    def BlueUnovaDriftveilColdGate.pbMessage(line); $blue_cold_gate_lines<<line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    events=state.fetch("field_events")
    events["UNOVA"]=[]
    QA.require!(BlueRegions.award(state,"UNOVA","BOLT"),"failed to prepare Bolt")
    ask
    QA.require!($blue_cold_gate_lines.empty?,"assigned before verified arrival")
    closed
    events["UNOVA"]=[EVENT::ARRIVED]
    QA.step(8)
    closed
    state["current"]="KANTO"
    ask
    QA.require!($blue_cold_gate_lines.empty?,"borrowed region got Unova assignment")
    state["current"]="UNOVA"
    ask
    ask
    QA.require!(events["UNOVA"]==[EVENT::ARRIVED,EVENT::ASSIGNED] && $blue_cold_gate_lines.length==1,
      "assignment missing or duplicated")
    incoming=QA.cross(scene,IN)
    QA.require!(!events["UNOVA"].include?(EVENT::ENTERED),"entering flag given on warp request")
    if $game_map.events.fetch(2).starting
      run_event(2)
    else
      QA.step(8)
      QA.start_door(CONFIRM)
      run_event(2)
    end
    QA.require!(events["UNOVA"]==[EVENT::ARRIVED,EVENT::ASSIGNED,EVENT::ENTERED] &&
      QA.position==[4015,*EVENT::STORAGE_ARRIVAL],"arrival was not recorded in Cold Storage")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    saved=$PokemonGlobal.blue_regions.fetch("field_events")
    saved["UNOVA"]=[]
    outgoing=QA.cross(scene,OUT)
    QA.require!(QA.position==[4019,*EVENT::CITY_RETURN] && $blue_cold_gate_lines.length==1 &&
      incoming.fetch("steps")>0 && outgoing.fetch("steps")>0 && Dir.empty?(saves),
      "safe escape absent or wrong save state")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:3")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaColdGateNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaColdGateNoModal)
  PluginManager.runPlugins
  BlueUnovaColdGateQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
