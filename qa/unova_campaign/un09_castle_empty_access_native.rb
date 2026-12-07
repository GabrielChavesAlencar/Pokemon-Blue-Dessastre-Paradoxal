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
    QA.path_to([54,10]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4040,54,10] && fields["UNOVA"]==[E::ELITE] &&
      $game_map.events.values.none? { |event| [event.x,event.y]==[54,10] },
      "anchor geometry caused an unproven event or choice")
    fields["UNOVA"]=[]
    E::LINKS.last(3).each { |edge| proof<<QA.cross(scene,edge) }
    QA.require!(proof.size==6 && proof.all? { |row| row.fetch("steps")>0 } &&
      QA.position==[4022,30,36] && (Dir.children(save_path)-["Auto 1.rxdata"]).empty?,
      "a player could not return from the empty Castle")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:4|6|"+Dir.children(save_path).length.to_s)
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
