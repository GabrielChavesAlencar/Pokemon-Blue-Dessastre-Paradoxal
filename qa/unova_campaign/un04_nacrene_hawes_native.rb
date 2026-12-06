module BlueUnovaNacreneHawesQA
  QA=BlueMapIDComposedQA
  TRAVEL=[
    {"source"=>4035,"event"=>1,"threshold"=>[20,8],"destination"=>4037,"arrival"=>[15,20]},
    {"source"=>4037,"event"=>2,"threshold"=>[15,0],"destination"=>4036,"arrival"=>[15,26]},
    {"source"=>4036,"event"=>1,"threshold"=>[15,27],"destination"=>4037,"arrival"=>[15,1]},
    {"source"=>4037,"event"=>1,"threshold"=>[15,21],"destination"=>4035,"arrival"=>[20,9]}
  ].freeze
  def self.deny(door)
    QA.start_door(door)
    interpreter=QA.start_interpreter(door.fetch("event"))
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"locked door transferred")
      Graphics.update if interpreter.running?
    end
    QA.require!(QA.position==[door.fetch("source"),*door.fetch("threshold")],"wrong blocked position")
    QA.step(2)
  end

  def self.tour
    QA.path_to(BlueUnovaNacreneHawes::STAND).each { |direction| QA.step(direction) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(3).starting,"Hawes action missing")
    interpreter=QA.start_interpreter(3)
    deadline=System.uptime+20
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"tour transferred or timed out")
      Graphics.update if interpreter.running?
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-hawes-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-hawes-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4035,4036,4037].all? { |n| infos.key?(n) } &&
      ![4002,4040,4044,4048,4076].any? { |n| infos.key?(n) },"wrong isolated map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4035,40,17]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!([[0,17],[41,17]].all? { |pt| [2,4,6,8].none? { |d| $game_map.passableStrict?(*pt,d) } },
                "Nacrene exits active before the story gate")
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO"),"no valid Trio control")
    marks=state.fetch("field_events")
    $blue_hawes_lines=[]
    def BlueUnovaNacreneHawes.pbMessage(line); $blue_hawes_lines << line; end
    deny(TRAVEL[0])
    marks["UNOVA"]=[BlueUnovaNacreneHawes::N_DONE]
    state["current"]="KANTO"
    deny(TRAVEL[0])
    state["current"]="UNOVA"
    reports=[QA.cross(scene,TRAVEL[0])]
    deny(TRAVEL[1])
    QA.require!($game_map.events.size==3 && $blue_hawes_lines.empty?,"wrong isolated museum events")
    tour
    QA.require!($blue_hawes_lines==BlueUnovaNacreneHawes::LINES &&
      marks["UNOVA"]==[BlueUnovaNacreneHawes::N_DONE,BlueUnovaNacreneHawes::DONE],"tour didn't mark once")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    tour
    QA.require!($blue_hawes_lines==BlueUnovaNacreneHawes::LINES,"tour repeated after round trip in memory")
    reports << QA.cross(scene,TRAVEL[1])
    QA.require!($game_map.events.size==1,"another gym event installed")
    $PokemonGlobal.blue_regions["current"]="KANTO"
    reports << QA.cross(scene,TRAVEL[2])
    reports << QA.cross(scene,TRAVEL[3])
    QA.require!(reports.size==4 && reports.all? { |r| r["steps"]>0 } &&
      QA.position==[4035,20,9] && !$game_map.events.values.any?(&:starting) && Dir.empty?(saves),
      "outward doors were locked or save occurred")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:4:3:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNacreneHawesNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNacreneHawesNoModal)
  PluginManager.runPlugins
  BlueUnovaNacreneHawesQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
