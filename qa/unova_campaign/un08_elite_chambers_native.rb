module BlueUnovaFirstEliteHallQA
  QA=BlueMapIDComposedQA
  A=BlueUnovaFirstEliteAttempt
  ENTRY={"source"=>4045,"event"=>1,"threshold"=>[19,5],"destination"=>4022,"arrival"=>[30,52]}.freeze
  EXIT={"source"=>4022,"event"=>1,"threshold"=>[30,54],"destination"=>4045,"arrival"=>[19,6]}.freeze
  PATHS=[
    [[24,39],[7,17],[6,18],[24,40]],[[28,39],[26,18],[25,19],[28,40]],
    [[32,39],[48,19],[47,20],[32,40]],[[36,39],[48,46],[47,47],[36,40]]
  ].each_with_index.map { |(inpt,a,outpt,b),i|
    [
      {"source"=>4022,"event"=>2+i,"threshold"=>inpt,"destination"=>4022,"arrival"=>a},
      {"source"=>4022,"event"=>6+i,"threshold"=>outpt,"destination"=>4022,"arrival"=>b},
    ]
  }.freeze
  def self.enter?
    return false if $DEBUG || QA.position!=[4045,19,5]
    state=BlueUnovaFennelCut.regional_state
    return false unless state
    ready=state.fetch("field_events").fetch("UNOVA",[]).include?("VICTORY_ROAD_LAST_STAIR_CLEARED")
    A.open(state,BlueRegions.local_achievements(state,"UNOVA"),ready)
  end
  def self.leave
    return false if QA.position!=[4022,30,54]
    A.clear(BlueUnovaFennelCut.regional_state)
  end
end

module BlueUnovaFirstEliteHallQAProof
  QA=BlueMapIDComposedQA
  E=BlueUnovaFirstEliteHallQA
  A=BlueUnovaFirstEliteAttempt
  def self.closed
    QA.start_door(E::ENTRY)
    it=QA.start_interpreter(1)
    max=System.uptime+4
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"unearned League entry opened")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[4045,19,5],"closed hall moved the player")
    QA.step(2)
  end
  def self.prove(profile)
    save_path=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(save_path),"scratch profile already used")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,save_path.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-elite-first-hall-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-elite-first-hall-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4022,4045].all? { |id| infos.key?(id) } && ![4040,4055,4074].any? { |m| infos.key?(m) },
      "narrow hall fixture must not include the Castle, Victory Road or other maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4045,19,26]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    s=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=s
    A::BADGES.first(7).each { |b| QA.require!(BlueRegions.award(s,"UNOVA",b),"missing first seven badge antecedents") }
    marks=s.fetch("field_events")
    marks["UNOVA"]=["VICTORY_ROAD_LAST_STAIR_CLEARED"]
    closed
    QA.require!(BlueRegions.award(s,"UNOVA","LEGEND"),"couldn't prepare eighth badge")
    marks["UNOVA"]=[]
    closed
    marks["UNOVA"]=["VICTORY_ROAD_LAST_STAIR_CLEARED"]
    before=Marshal.dump(s)
    trip=[QA.cross(scene,E::ENTRY)]
    [2,0,3,1].each do |index|
      trip<<QA.cross(scene,E::PATHS.fetch(index).first)
      QA.require!(A.current(s).fetch("wins").empty? && !A.completed?(s),"walking into a chamber counted as winning")
      trip<<QA.cross(scene,E::PATHS.fetch(index).last)
    end
    trip<<QA.cross(scene,E::EXIT)
    QA.require!(trip.length==10 && trip.all? { |row| row.fetch("steps")>0 } &&
      QA.position==[4045,19,6] && Marshal.dump(s)==before && (Dir.children(save_path)-["Auto 1.rxdata"]).empty?,
      "first-run hall trapped a player or left campaign state")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n4:2:0|10|"+Dir.children(save_path).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaFirstEliteHallQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaFirstEliteHallQANoModal)
  PluginManager.runPlugins
  BlueUnovaFirstEliteHallQAProof.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
