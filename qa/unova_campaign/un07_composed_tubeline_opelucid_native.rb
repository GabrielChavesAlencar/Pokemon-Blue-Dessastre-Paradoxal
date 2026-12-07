module BlueUnovaTubelineGateQA
  QA=BlueMapIDComposedQA
  CUSTODY="UNOVA_BW1_NEUTRAL_STONE_CUSTODY".freeze
  TALK="TUBELINE_GHETSIS_AFTER_CUSTODY".freeze
  ARRIVED="OPELUCID_ARRIVED_FROM_ROUTE9".freeze
  STATEMENT="Ghetsis: Sua busca já chegou até esta ponte. Em Opelucid, você vai ouvir outra parte da história."
  E=[
    [4053,1,[43,15],4068,[1,13]],[4068,2,[49,13],4054,[1,13]],
    [4054,2,[39,13],4041,[1,18]],[4041,1,[0,18],4054,[38,13]],
    [4054,1,[0,13],4068,[48,13]],[4068,1,[0,13],4053,[42,15]]
  ].map { |a,i,pt,b,to| {"source"=>a,"event"=>i,"threshold"=>pt,"destination"=>b,"arrival"=>to} }.freeze
  def self.open?(mid,x,y)
    return false if $DEBUG || QA.position!=[mid,x,y]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(CUSTODY)
  end
  def self.story_state
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
    events=state.fetch("field_events")
    events if events.fetch("UNOVA",[]).include?(CUSTODY)
  end
  def self.east?
    e=story_state
    open?(4068,49,13) && e && e.fetch("UNOVA",[]).include?(TALK)
  end
  def self.plaza?
    e=story_state
    open?(4054,39,13) && e && e.fetch("UNOVA",[]).include?(TALK)
  end
  def self.ghetsis
    return false unless !$DEBUG && QA.position==[4068,26,13] && $game_player.direction==8
    e=story_state
    return false unless e && !e.fetch("UNOVA",[]).include?(TALK)
    pbMessage(STATEMENT)
    e["UNOVA"]=e.fetch("UNOVA",[])+[TALK]
    true
  end
  def self.arrival
    e=story_state
    return false unless !$DEBUG && QA.position==[4041,6,18] && e
    f=e.fetch("UNOVA",[])
    return false if !f.include?(TALK) || f.include?(ARRIVED)
    e["UNOVA"]=f+[ARRIVED]
    true
  end
  def self.talk
    QA.path_to([26,13]).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(3).starting,"Tubeline Ghetsis cannot be faced")
    it=QA.start_interpreter(3)
    max=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"Ghetsis speech skipped the bridge")
      Graphics.update if it.running?
    end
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
    QA.require!(infos.size==211 && [4041,4053,4054,4068].all? { |id| infos.key?(id) } &&
      ![4017,4024,4034,4040,4042,4045,4046].any? { |id| infos.key?(id) },"fixture exceeded corridor scope")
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
    closed(E[1])
    $blue_tubeline_lines=[]
    def BlueUnovaTubelineGateQA.pbMessage(line); $blue_tubeline_lines<<line; end
    talk
    talk
    QA.require!(marks["UNOVA"]==[CUSTODY,TALK] && $blue_tubeline_lines==[STATEMENT],
      "Ghetsis scene duplicated or rewrote the dragon choice")
    proof<<QA.cross(scene,E[1])
    proof<<QA.cross(scene,E[2])
    QA.start_door({"source"=>4041,"event"=>2,"threshold"=>[6,18]})
    it=QA.start_interpreter(2)
    max=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"arrival skipped the city threshold")
      Graphics.update if it.running?
    end
    QA.require!(marks["UNOVA"]==[CUSTODY,TALK,ARRIVED] && [2,4,6,8].none? { |d| $game_map.passableStrict?(23,0,d) },
      "Opelucid arrival was not earned, or Route 10 opened")
    marks["UNOVA"]=[]
    [3,4,5].each { |i| proof<<QA.cross(scene,E[i]) }
    QA.require!(proof.length==6 && proof.all? { |row| row.fetch("steps")>0 } &&
       QA.position==[4053,42,15] && (Dir.children(saves)-["Auto 1.rxdata"]).empty?,"unsafe neutral Tubeline roundtrip")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:6|6|1:1|"+Dir.children(saves).length.to_s)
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
