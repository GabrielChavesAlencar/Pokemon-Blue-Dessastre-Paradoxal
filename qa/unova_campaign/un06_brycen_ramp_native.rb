module BlueUnovaIcirrusRamp
  SIDES={out:[31,25,35,25],back:[35,25,31,25]}.freeze
  def self.cross(key)
    edge=SIDES[key]
    return false if $DEBUG || !edge || !$game_map || $game_map.map_id!=4025 || !$game_player
    x,y,tx,ty=edge
    return false unless [$game_player.x,$game_player.y]==[x,y] && !$game_player.jumping? &&
      $game_map.passableStrict?(tx,ty,tx>x ? 6 : 4)
    if key==:out
      state=BlueUnovaFennelCut.regional_state
      return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("JET") &&
        state.fetch("field_events").fetch("UNOVA",[]).include?("ICIRRUS_BRYCEN_CURVED_RAIL_SET")
    end
    $game_player.jump(tx-x,ty-y)
    [$game_player.x,$game_player.y]==[tx,ty]
  end
end

module BlueUnovaIcirrusRampQA
  QA=BlueMapIDComposedQA
  def self.press(id,target)
    QA.require!($game_player.check_event_trigger_here([0]) && $game_map.events.fetch(id).starting,
      "ramp action did not start on its tile")
    i=QA.start_interpreter(id)
    finish=System.uptime+6
    saw=false
    while i.running? || $game_player.jumping?
      i.update if i.running?
      saw||=$game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      QA.require!(!$game_temp.player_transferring && System.uptime<finish,"ramp caused a portal or hung")
    end
    QA.require!(QA.position==[4025,*target],"ramp landed at the wrong dry bank")
    saw
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"unexpected save fixture")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-icirrus-ice-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-icirrus-ice-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4025) && !infos.key?(4040),"unexpected ramp map scope")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4025,31,25]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","JET"),"Jet fixture unavailable")
    flags=state.fetch("field_events")
    flags["UNOVA"]=[]
    $game_player.move_generic(6,true)
    QA.require!(QA.position==[4025,31,25],"chasm walkable")
    QA.require!(!press(1,[31,25]),"jump before rail")
    flags["UNOVA"]=["ICIRRUS_BRYCEN_CURVED_RAIL_SET"]
    state["current"]="KANTO"
    QA.require!(!press(1,[31,25]),"wrong-region outbound jump")
    state["current"]="UNOVA"
    QA.require!(press(1,[35,25]) && !$game_player.pbTerrainTag.ice,"no native outbound jump")
    flags["UNOVA"]=[]
    QA.require!(press(2,[31,25]) && Dir.empty?(saves),"native safe return was blocked")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n4:4|2:2")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaIcirrusRampNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaIcirrusRampNoModal)
  PluginManager.runPlugins
  BlueUnovaIcirrusRampQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
