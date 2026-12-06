module BlueUnovaIcirrusCurve
  MARK="ICIRRUS_BRYCEN_CURVED_RAIL_SET".freeze
  CORNER=[8,19].freeze
  def self.flags
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("JET")
    events=state.fetch("field_events")
    events if events.fetch("UNOVA",[]).include?("ICIRRUS_ARRIVED_FROM_TWIST")
  end
  def self.press
    return false unless !$DEBUG && $game_map && $game_map.map_id==4025 && $game_player &&
      [$game_player.x,$game_player.y]==[8,33]
    events=flags
    return false unless events && !events.fetch("UNOVA",[]).include?(MARK)
    events["UNOVA"]=events.fetch("UNOVA",[])+[MARK]
    true
  end
  def self.turn
    return if $DEBUG || !$game_map || $game_map.map_id!=4025 || !$game_player ||
      !$PokemonGlobal || !$PokemonGlobal.ice_sliding || [$game_player.x,$game_player.y]!=CORNER
    events=flags
    return unless events && events.fetch("UNOVA",[]).include?(MARK)
    case $game_player.direction
    when 8 then $game_player.turn_right
    when 4 then $game_player.turn_down
    end
  end
end
EventHandlers.add(:on_step_taken,:blue_unova_brycen_curved_rail,proc { |*_| BlueUnovaIcirrusCurve.turn })

module BlueUnovaIcirrusCurveQA
  QA=BlueMapIDComposedQA
  C=BlueUnovaIcirrusCurve
  def self.glide(scene,start,direction,expected)
    QA.require!(QA.position==[4025,*start] && !$game_player.pbTerrainTag.ice && !$PokemonGlobal.ice_sliding,
      "bad dry start to curved ice")
    $game_player.move_generic(direction,true)
    deadline=System.uptime+22
    trace=[]
    moving=false
    loop do
      Graphics.update
      Input.update
      scene.update
      point=[$game_player.x,$game_player.y]
      trace<<point unless trace.last==point
      moving||=$PokemonGlobal.ice_sliding
      break if point==expected.last && !$game_player.moving? && !$PokemonGlobal.ice_sliding
      QA.require!($game_map.map_id==4025 && System.uptime<deadline && trace==expected.first(trace.size),
        "curve followed the wrong lane: #{trace.inspect}")
    end
    QA.require!(trace==expected && moving && !$game_player.pbTerrainTag.ice,"not a native glide to a dry bank")
    trace.size
  end
  def self.rail
    QA.path_to([8,32]).each { |direction| QA.step(direction) }
    QA.step(2)
    QA.require!($game_map.events.fetch(1).starting,"rail switch did not start")
    i=QA.start_interpreter(1)
    deadline=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"rail switch changed map")
      Graphics.update if i.running?
    end
    QA.step(8)
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-icirrus-ice-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-icirrus-ice-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4025) && ![4017,4024,4040,4053].any? { |m| infos.key?(m) },
      "wrong ice fixture map scope")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4025,8,34]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    flags=state.fetch("field_events")
    flags["UNOVA"]=[]
    QA.require!(BlueRegions.award(state,"UNOVA","JET"),"failed to prepare Jet")
    rail
    QA.require!(!flags["UNOVA"].include?(C::MARK),"rail set before Icirrus arrival")
    flags["UNOVA"]=["ICIRRUS_ARRIVED_FROM_TWIST"]
    QA.path_to([8,30]).each { |d| QA.step(d) }
    a=glide(scene,[8,30],8,29.downto(18).map { |y| [8,y] })
    b=glide(scene,[8,18],2,19.upto(30).map { |y| [8,y] })
    rail
    rail
    QA.require!(flags["UNOVA"].count(C::MARK)==1,"curve switch repeated")
    QA.path_to([8,30]).each { |d| QA.step(d) }
    c=glide(scene,[8,30],8,29.downto(19).map { |y| [8,y] }+9.upto(25).map { |x| [x,19] })
    d=glide(scene,[25,19],4,24.downto(8).map { |x| [x,19] }+20.upto(30).map { |y| [8,y] })
    QA.path_to([8,34]).each { |dir| QA.step(dir) }
    QA.require!([a,b,c,d]==[12,12,28,28] && QA.position==[4025,8,34] && Dir.empty?(saves),
      "curve was not a single direction or did not return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n12:12:28:28")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaIcirrusCurveNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaIcirrusCurveNoModal)
  PluginManager.runPlugins
  BlueUnovaIcirrusCurveQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
