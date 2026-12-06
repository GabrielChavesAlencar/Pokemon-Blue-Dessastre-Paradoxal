module BlueUnovaMistraltonRoute7Entrance
  ARRIVED="MISTRALTON_ARRIVED_FROM_CHARGESTONE".freeze
  def self.open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4032 || !$game_player ||
      [$game_player.x,$game_player.y]!=[43,18]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(ARRIVED)
  end
end

module BlueUnovaMistraltonRoute7QA
  QA=BlueMapIDComposedQA
  E=BlueUnovaMistraltonRoute7Entrance
  IN={"source"=>4032,"event"=>1,"threshold"=>[43,18],"destination"=>4052,"arrival"=>[1,24]}.freeze
  OUT={"source"=>4052,"event"=>1,"threshold"=>[0,24],"destination"=>4032,"arrival"=>[42,18]}.freeze
  def self.try_closed
    QA.start_door(IN)
    i=QA.start_interpreter(1)
    limit=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"Route 7 opened before regional arrival")
      Graphics.update if i.running?
    end
    QA.require!(QA.position==[4032,43,18],"closed Route 7 moved the player")
    QA.step(4)
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-mistralton-route7-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-mistralton-route7-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4032,4052].all? { |id| infos.key?(id) } &&
      ![4012,4014,4033,4040,4051,4069].any? { |id| infos.key?(id) },"forward plans were accidentally mounted")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4032,21,33]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"failed to prepare Quake")
    events=state.fetch("field_events")
    events["UNOVA"]=[]
    try_closed
    events["UNOVA"]=[E::ARRIVED]
    state["current"]="KANTO"
    try_closed
    state["current"]="UNOVA"
    inbound=QA.cross(scene,IN)
    QA.require!(QA.position==[4052,1,24] && [2,4,6,8].none? { |d|
      $game_map.passableStrict?(16,0,d) || $game_map.passableStrict?(39,15,d) },
      "Celestial Tower or Twist Mountain opened early")
    steps=QA.path_to([16,1])
    QA.require!(steps.any?,"tower approach wasn't walkable")
    steps.each { |d| QA.step(d) }
    QA.require!(QA.position==[4052,16,1] && $game_map.events.size==1,"unknown Route 7 encounters")
    events["UNOVA"]=[]
    outbound=QA.cross(scene,OUT)
    QA.require!(inbound.fetch("steps")>0 && outbound.fetch("steps")>0 &&
      QA.position==[4032,42,18] && Dir.empty?(saves),"couldn't return from Route 7")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:2")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaMistraltonRoute7NoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaMistraltonRoute7NoModal)
  PluginManager.runPlugins
  BlueUnovaMistraltonRoute7QA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
