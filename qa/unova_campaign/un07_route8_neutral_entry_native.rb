module BlueUnovaRoute8Entry
  QA=BlueMapIDComposedQA
  IN={"source"=>4024,"event"=>1,"threshold"=>[43,15],"destination"=>4053,"arrival"=>[1,15]}.freeze
  OUT={"source"=>4053,"event"=>1,"threshold"=>[0,15],"destination"=>4024,"arrival"=>[42,15]}.freeze
  ARRIVED="ICIRRUS_ARRIVED_FROM_TWIST".freeze
  def self.open?
    return false if $DEBUG || QA.position!=[4024,43,15]
    state=BlueUnovaFennelCut.regional_state
    state && state.fetch("field_events").fetch("UNOVA",[]).include?(ARRIVED)
  end
  def self.closed
    QA.start_door(IN)
    event=QA.start_interpreter(1)
    until_at=System.uptime+4
    while event.running?
      event.update
      QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"vestibule opened early or for another region")
      Graphics.update if event.running?
    end
    QA.require!(QA.position==[4024,43,15],"closed entry moved the player")
    QA.step(4)
  end
  def self.prove(profile)
    save_path=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(save_path),"scratch save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,save_path.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-route8-entry-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-route8-entry-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4024,4053].all? { |n| infos.key?(n) } &&
       ![4025,4034,4040,4041,4045,4017,4068,4069].any? { |n| infos.key?(n) },"unexpected Route 8 fixture maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4024,22,6]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    closed
    state.fetch("field_events")["UNOVA"]=[ARRIVED]
    state["current"]="KANTO"
    closed
    state["current"]="UNOVA"
    there=QA.cross(scene,IN)
    QA.path_to([42,15]).each { |step| QA.step(step) }
    QA.require!(QA.position==[4053,42,15] && !$game_player.pbTerrainTag.ice &&
      !BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE") &&
      [2,4,6,8].none? { |dir| $game_map.passableStrict?(43,15,dir) || $game_map.passableStrict?(24,0,dir) },
      "neutral eastern corridor required Freeze, or a later portal opened")
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    back=QA.cross(scene,OUT)
    QA.require!(there.fetch("steps")>0 && back.fetch("steps")>0 && QA.position==[4024,42,15] && Dir.empty?(save_path),
      "the unmarked player could not return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n0:1:2|2|"+Dir.children(save_path).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRoute8EntryNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRoute8EntryNoModal)
  PluginManager.runPlugins
  BlueUnovaRoute8Entry.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
