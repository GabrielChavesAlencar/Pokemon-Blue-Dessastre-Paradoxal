module BlueUnovaChargestoneEntry
  def self.open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4051 || !$game_player ||
      [$game_player.x,$game_player.y]!=[21,0]
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE")
    local=state.fetch("field_events").fetch("UNOVA",[])
    [BlueUnovaDriftveilClay::WON,BlueUnovaDriftveilClayReward::PAID].all? { |mark| local.include?(mark) }
  end
end

module BlueUnovaChargestoneEntryQA
  QA=BlueMapIDComposedQA
  ENTER={"source"=>4051,"event"=>1,"threshold"=>[21,0],"destination"=>4014,"arrival"=>[19,28]}.freeze
  EXIT={"source"=>4014,"event"=>1,"threshold"=>[19,29],"destination"=>4051,"arrival"=>[21,1]}.freeze

  def self.closed
    QA.start_door(ENTER)
    i=QA.start_interpreter(1)
    deadline=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"Chargestone opened without its earned prerequisites")
      Graphics.update if i.running?
    end
    QA.require!(QA.position==[4051,21,0],"wrong blocked cavern endpoint")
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
      ![4019,4021,4032,4040,4052,4069].any? { |id| infos.key?(id) },"cave proof mounted extra maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4051,21,5]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    flags=state.fetch("field_events")
    clay=BlueUnovaDriftveilClay::WON
    gift=BlueUnovaDriftveilClayReward::PAID
    flags["UNOVA"]=[clay,gift]
    closed
    QA.require!(BlueRegions.award(state,"UNOVA","QUAKE"),"failed to prepare QUAKE")
    flags["UNOVA"]=[clay]
    closed
    flags["UNOVA"]=[clay,gift]
    state["current"]="KANTO"
    closed
    state["current"]="UNOVA"
    inward=QA.cross(scene,ENTER)
    walk=QA.path_to([19,14])
    QA.require!(walk.size==14 && !$game_player.pbTerrainTag.ice,"wrong neutral cave walk")
    walk.each do |direction|
      QA.step(direction)
      QA.require!(!$game_player.pbTerrainTag.ice && !$PokemonGlobal.ice_sliding,"gallery triggered Cold Storage ice behavior")
    end
    $game_player.move_generic(8,true)
    QA.require!(QA.position==[4014,19,14] && $game_map.events.size==1 &&
      [2,4,6,8].none? { |dir| $game_map.passableStrict?(19,0,dir) },
      "crystal gate or the Mistralton exit opened early")
    flags["UNOVA"]=[]
    outward=QA.cross(scene,EXIT)
    QA.require!(inward.fetch("steps")>0 && outward.fetch("steps")>0 &&
      QA.position==[4051,21,1] && Dir.empty?(saves),"return trapped the player or wrote a save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:3:14")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaChargestoneNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaChargestoneNoModal)
  PluginManager.runPlugins
  BlueUnovaChargestoneEntryQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
