module BlueUnovaCastleAnchorQA
  STAMP="N_CASTLE_ANCHOR_N_SCENE_SEEN".freeze
  LINE="N: Chegamos ao lugar onde o futuro de Unova será decidido."
  def self.scene
    return false if @busy || $DEBUG || !$game_map || $game_map.map_id!=4040 || !$game_player ||
      [$game_player.x,$game_player.y]!=[54,10] || $game_player.direction!=8
    s=BlueUnovaFennelCut.regional_state
    return false unless s && BlueRegions.local_achievements(s,"UNOVA").include?("LEGEND")
    f=s.fetch("field_events")
    known=f.fetch("UNOVA",[])
    return false unless known.include?(BlueUnovaCastleEmptyGate::ELITE) && !known.include?(STAMP)
    @busy=true
    begin
      pbMessage(LINE)
      f["UNOVA"]=known+[STAMP]
      true
    ensure
      @busy=false
    end
  end
end

module BlueUnovaCastleEmptyGate
  QA=BlueMapIDComposedQA
  ELITE="UNOVA_FIRST_ELITE_FOUR_WINS_RECORDED".freeze
  LINKS=[
    [4022,1,[30,35],4040,[8,53]],[4040,2,[22,42],4040,[31,39]],
    [4040,4,[40,27],4040,[47,20]],[4040,5,[46,21],4040,[39,27]],
    [4040,3,[30,40],4040,[21,42]],[4040,1,[8,54],4022,[30,36]]
  ].map { |m,id,p,to,at| {"source"=>m,"event"=>id,"threshold"=>p,"destination"=>to,"arrival"=>at} }.freeze
  def self.open?
    return false if $DEBUG || QA.position!=[4022,30,35]
    state=BlueUnovaFennelCut.regional_state
    state && state.fetch("field_events").fetch("UNOVA",[]).include?(ELITE) &&
      BlueRegions.local_achievements(state,"UNOVA").include?("LEGEND")
  end
  def self.closed
    QA.start_door(LINKS.first)
    i=QA.start_interpreter(1)
    limit=System.uptime+4
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"unqualified Castle access")
      Graphics.update if i.running?
    end
    QA.require!(QA.position==[4022,30,35],"closed gate transferred")
    QA.step(2)
  end
end

module BlueUnovaCastleEmptyGateQAProof
  QA=BlueMapIDComposedQA
  E=BlueUnovaCastleEmptyGate
  def self.talk
    QA.path_to([54,10]).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(6).starting,"could not face the neutral N scene")
    it=QA.start_interpreter(6)
    limit=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"N scene moved off the anchor")
      Graphics.update if it.running?
    end
  end
  def self.prove(profile)
    save_path=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(save_path),"disposable profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,save_path.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-castle-neutral-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-castle-neutral-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4022,4040].all? { |m| infos.key?(m) } &&
      [4045,4055,4074].none? { |m| infos.key?(m) },"wrong neutral Castle QA scope")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4022,30,52]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    fields=state.fetch("field_events")
    fields["UNOVA"]=[]
    QA.require!(BlueRegions.award(state,"UNOVA","LEGEND"),"expected Legend baseline")
    E.closed
    fields["UNOVA"]=[E::ELITE]
    state["current"]="SINNOH"
    E.closed
    state["current"]="UNOVA"
    proof=E::LINKS.first(3).map { |edge| QA.cross(scene,edge) }
    $blue_castle_neutral_text=[]
    def BlueUnovaCastleAnchorQA.pbMessage(line); $blue_castle_neutral_text<<line; end
    state["current"]="KANTO"
    talk
    QA.require!($blue_castle_neutral_text.empty? && fields["UNOVA"]==[E::ELITE],"wrong region activated N anchor")
    state["current"]="UNOVA"
    talk
    talk
    QA.require!(QA.position==[4040,54,10] && fields["UNOVA"]==[E::ELITE,BlueUnovaCastleAnchorQA::STAMP] &&
      $blue_castle_neutral_text==[BlueUnovaCastleAnchorQA::LINE],"anchor dialogue duplicated or set a choice")
    E::LINKS.last(3).each { |edge| proof<<QA.cross(scene,edge) }
    QA.require!(proof.size==6 && proof.all? { |row| row.fetch("steps")>0 } &&
      QA.position==[4022,30,36] && (Dir.children(save_path)-["Auto 1.rxdata"]).empty?,
      "a player could not return from the empty Castle")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:4|6|1:0|"+Dir.children(save_path).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaCastleEmptyGateQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaCastleEmptyGateQANoModal)
  PluginManager.runPlugins
  BlueUnovaCastleEmptyGateQAProof.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
