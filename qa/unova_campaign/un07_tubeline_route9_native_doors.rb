module BlueUnovaTubelineGateQA
  QA=BlueMapIDComposedQA
  CUSTODY="UNOVA_BW1_NEUTRAL_STONE_CUSTODY".freeze
  E=[
    [4053,1,[43,15],4068,[1,13]],[4068,2,[49,13],4054,[1,13]],
    [4054,1,[0,13],4068,[48,13]],[4068,1,[0,13],4053,[42,15]]
  ].map { |a,i,pt,b,to| {"source"=>a,"event"=>i,"threshold"=>pt,"destination"=>b,"arrival"=>to} }.freeze
  def self.open?(mid,x,y)
    return false if $DEBUG || QA.position!=[mid,x,y]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(CUSTODY)
  end
  def self.closed(edge)
    QA.start_door(edge)
    it=QA.start_interpreter(edge.fetch("event"))
    max=System.uptime+4
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"gate opened or stalled without custody")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[edge.fetch("source"),*edge.fetch("threshold")],"closed gate moved a player")
    QA.step(4)
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"scratch save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-tubeline-entry-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-tubeline-entry-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4053,4054,4068].all? { |id| infos.key?(id) } &&
      ![4017,4024,4034,4040,4041,4045,4046].any? { |id| infos.key?(id) },"fixture exceeded corridor scope")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4053,39,15]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    marks=state.fetch("field_events")
    QA.require!(BlueRegions.award(state,"UNOVA","FREEZE"),"Freeze antecedent unavailable")
    closed(E[0])
    marks["UNOVA"]=[CUSTODY]
    state["current"]="KANTO"
    closed(E[0])
    state["current"]="UNOVA"
    proof=[QA.cross(scene,E[0])]
    marks["UNOVA"]=[]
    closed(E[1])
    marks["UNOVA"]=[CUSTODY]
    proof<<QA.cross(scene,E[1])
    QA.path_to([38,13]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4054,38,13] && [2,4,6,8].none? { |d| $game_map.passableStrict?(39,13,d) },
      "Route 9 activated the unproven Opelucid border")
    marks["UNOVA"]=[]
    proof<<QA.cross(scene,E[2])
    proof<<QA.cross(scene,E[3])
    QA.require!(proof.length==4 && proof.all? { |row| row.fetch("steps")>0 } &&
       QA.position==[4053,42,15] && Dir.empty?(saves),"unsafe neutral Tubeline roundtrip")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:4|4|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaTubelineGateQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaTubelineGateQANoModal)
  PluginManager.runPlugins
  BlueUnovaTubelineGateQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
