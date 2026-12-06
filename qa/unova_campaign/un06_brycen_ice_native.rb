module BlueUnovaIcirrusIce
  MARK="ICIRRUS_BRYCEN_ICE_SWITCH".freeze
  ARRIVED="ICIRRUS_ARRIVED_FROM_TWIST".freeze
  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("JET")
    events=state.fetch("field_events")
    events if events.fetch("UNOVA",[]).include?(ARRIVED)
  end
  def self.open?
    events=local
    events && events.fetch("UNOVA",[]).include?(MARK)
  end
  def self.press
    return false if $DEBUG || !$game_map || $game_map.map_id!=4025 || !$game_player ||
      [$game_player.x,$game_player.y]!=[24,20]
    events=local
    return false unless events && !open?
    events["UNOVA"]=events.fetch("UNOVA",[])+[MARK]
    $game_map.blue_unova_open_ice_gate!
    true
  end
end
module BlueUnovaIcirrusIceMap
  def setup(mid)
    rv=super
    blue_unova_open_ice_gate! if mid==4025 && BlueUnovaIcirrusIce.open?
    rv
  end
  def blue_unova_open_ice_gate!
    @map.data[25,13,1]=0 if map_id==4025
  end
end
Game_Map.prepend(BlueUnovaIcirrusIceMap)

module BlueUnovaIcirrusIceQA
  QA=BlueMapIDComposedQA
  ICE=BlueUnovaIcirrusIce
  def self.slide(scene,trip)
    a,d,b,steps=trip
    QA.require!(QA.position==[4025,*a] && !$game_player.pbTerrainTag.ice &&
      !$PokemonGlobal.ice_sliding,"tried starting a slide on the wrong tile")
    $game_player.move_generic(d,true) # The only commanded direction per lane.
    deadline=System.uptime+20
    moving=false
    positions=[]
    loop do
      Graphics.update
      Input.update
      scene.update
      point=[$game_player.x,$game_player.y]
      positions << point if positions.last!=point
      moving||=$PokemonGlobal.ice_sliding
      break if point==b && !$game_player.moving? && !$PokemonGlobal.ice_sliding
      QA.require!($game_map.map_id==4025 && (a[0]==b[0] ? point[0]==a[0] : point[1]==a[1]) &&
        System.uptime<deadline,"native slide didn't stop at the intended bank: #{trip.inspect} got #{point.inspect}")
    end
    QA.require!(moving && positions.length==steps && !$game_player.pbTerrainTag.ice &&
      $game_player.walk_anime,"slide did not use native automatic movement or restore animation")
    positions.length
  end


  def self.press
    QA.require!(QA.position==[4025,25,19],"switch must begin on the dry pivot")
    QA.step(2)
    QA.step(4)
    QA.require!($game_map.events.fetch(1).starting,"ice switch did not start")
    i=QA.start_interpreter(1)
    deadline=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"switch moved the player")
      Graphics.update if i.running?
    end
    QA.step(6)
    QA.step(8)
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    data=Module.new
    data.const_set(:REGISTRY,load_data("Data/blue-unova-icirrus-ice-registry.dat"))
    Object.const_set(:BlueRegionData,data)
    load File.expand_path("Data/blue-unova-icirrus-ice-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4025) && ![4017,4024,4040,4053,4069].any? { |id| infos.key?(id) },
      "Brycen ice fixture mounted unrelated maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4025,8,34]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","JET") && GameData::TerrainTag.get(12).ice,"missing badge or native Ice")
    flags=state.fetch("field_events")
    flags["UNOVA"]=[]
    QA.path_to([8,30]).each { |d| QA.step(d) }
    a=slide(scene,[[8,30],8,[8,19],11])
    b=slide(scene,[[8,19],6,[25,19],17])
    c=slide(scene,[[25,19],8,[25,14],5])
    $game_player.move_generic(8,true)
    QA.require!(QA.position==[4025,25,14] && !ICE.open?,"closed gate didn't physically stop the skater")
    slide(scene,[[25,14],2,[25,19],5])
    press
    QA.require!(!ICE.open?,"switch worked before Icirrus arrival")
    flags["UNOVA"]=[ICE::ARRIVED]
    state["current"]="KANTO"
    press
    QA.require!(!flags["UNOVA"].include?(ICE::MARK),"wrong region switched the vault")
    state["current"]="UNOVA"
    press
    press
    QA.require!(flags["UNOVA"]==[ICE::ARRIVED,ICE::MARK] && ICE.open?,"correct switch failed or replayed")
    slide(scene,[[25,19],8,[25,14],5])
    d=slide(scene,[[25,14],8,[25,8],6])
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    QA.require!(ICE.open? && !BlueRegions.local_achievements($PokemonGlobal.blue_regions,"UNOVA").include?("FREEZE"),
      "ice clearance claimed a Freeze badge")
    e=slide(scene,[[25,8],2,[25,14],6])
    f=slide(scene,[[25,14],2,[25,19],5])
    g=slide(scene,[[25,19],4,[8,19],17])
    h=slide(scene,[[8,19],2,[8,30],11])
    QA.path_to([8,34]).each { |k| QA.step(k) }
    QA.require!([a,b,c,d,e,f,g,h]==[11,17,5,6,6,5,17,11] &&
      QA.position==[4025,8,34] && $game_map.events.size==1 && Dir.empty?(saves),
      "source-pinned ice return did not match")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n11:17:5:6:6:5:17:11|3:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaIcirrusIceNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaIcirrusIceNoModal)
  PluginManager.runPlugins
  BlueUnovaIcirrusIceQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
