module BlueUnovaPinwheelGateQA
  QA=BlueMapIDComposedQA
  GATE=BlueUnovaPinwheelGate
  OUT={"source"=>4035,"event"=>1,"threshold"=>[0,17],"destination"=>4044,"arrival"=>[46,29]}.freeze
  BACK={"source"=>4044,"event"=>1,"threshold"=>[47,29],"destination"=>4035,"arrival"=>[1,17]}.freeze
  FINAL=[9,7].freeze

  def self.sealed?(map)
    [2,4,6,8].none? { |d| map.passableStrict?(22,20,d) }
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-pinwheel-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-pinwheel-regions.rb",Dir.pwd)
    Game_Map.prepend(GATE::ScratchMapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4035,4044].all? { |m| infos.key?(m) } &&
      ![4010,4040,4048,4065,4076].any? { |m| infos.key?(m) },"wrong isolated forest fixture")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4035,1,17]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    events=state.fetch("field_events")
    both=[GATE::THEFT,GATE::PLAN]
    events["UNOVA"]=both.dup
    travel=[QA.cross(scene,OUT)]
    QA.require!(sealed?($game_map) && $game_map.events.size==1,"inner gate opened without Basic")
    outer=QA.path_to([29,29])
    outer.each { |d| QA.step(d) }
    QA.require!(outer.length==17 && QA.position==[4044,29,29],"outer area requires the story prematurely")
    travel << QA.cross(scene,BACK)
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"could not prepare Basic")
    events["UNOVA"]=[GATE::THEFT]
    travel << QA.cross(scene,OUT)
    QA.require!(sealed?($game_map),"inner gate opened without Burgh plan")
    travel << QA.cross(scene,BACK)
    events["UNOVA"]=both.dup
    state["current"]="KANTO"
    copy=Game_Map.new
    copy.setup(4044)
    QA.require!(sealed?(copy),"borrowed regional permission")
    state["current"]="UNOVA"
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    travel << QA.cross(scene,OUT)
    QA.require!(!sealed?($game_map) && [2,4,6,8].none? { |d| $game_map.passableStrict?(20,0,d) },
      "inner gate not restored or Skyarrow prematurely opened")
    there=QA.path_to(FINAL)
    there.each { |d| QA.step(d) }
    QA.require!(QA.position==[4044,*FINAL] && $game_map.events.size==1 && !$game_map.events.values.any?(&:starting),
      "final Plasma landmark wasn't inert")
    back=QA.path_to([46,29])
    back.each { |d| QA.step(d) }
    travel << QA.cross(scene,BACK)
    QA.require!(travel.size==6 && there.length==59 && back.length==59 &&
      QA.position==[4035,1,17] && Dir.empty?(saves),"wrong return or unexpected game save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n6:3:17:59:59")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaPinwheelGateNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaPinwheelGateNoModal)
  PluginManager.runPlugins
  BlueUnovaPinwheelGateQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
