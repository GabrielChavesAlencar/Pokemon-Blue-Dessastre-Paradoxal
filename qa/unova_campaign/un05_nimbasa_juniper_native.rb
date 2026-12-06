module BlueUnovaNimbasaJuniperQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaNimbasaJuniper
  OUT={"source"=>4049,"event"=>1,"threshold"=>[21,0],"destination"=>4038,"arrival"=>[21,36]}.freeze
  RETURN={"source"=>4038,"event"=>1,"threshold"=>[21,37],"destination"=>4049,"arrival"=>[21,1]}.freeze

  def self.talk
    QA.path_to(EVENT::STAND).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(2).starting,"return scene did not start")
    interpreter=QA.start_interpreter(2)
    deadline=System.uptime+15
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"return scene transferred or timed out")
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
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-juniper-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-juniper-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4038,4049].all? { |n| infos.key?(n) } &&
      ![4002,4010,4039,4040,4048,4050].any? { |n| infos.key?(n) },"wrong isolated map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4049,21,38]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    def BlueUnovaNimbasaJuniper.pbMessage(*); end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","INSECT") && GameData::Item.exists?(EVENT::ITEM),
                "fixture progress or Ultra Ball missing")
    marks=EVENT::PREREQUISITES[0...-1]
    events=state.fetch("field_events")
    events["UNOVA"]=marks.dup
    QA.require!($bag.add_all(EVENT::ITEM,2),"unable to test existing Ultra Balls")
    talk
    QA.require!($bag.quantity(EVENT::ITEM)==2 && events["UNOVA"]==marks,"Juniper paid before Cheren")
    marks << EVENT::PREREQUISITES.last
    events["UNOVA"]=marks.dup
    QA.start_door(OUT)
    it=QA.start_interpreter(1)
    deadline=System.uptime+5
    while it.running? && !$game_temp.player_transferring
      it.update
      QA.require!(System.uptime<deadline,"locked gate interpreter hung")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[4049,21,0] && !$game_temp.player_transferring,"Nimbasa opened before Juniper")
    QA.step(2)
    state["current"]="KANTO"
    talk
    QA.require!($bag.quantity(EVENT::ITEM)==2 && events["UNOVA"]==marks,"reward outside Unova")
    state["current"]="UNOVA"
    talk
    QA.require!($bag.quantity(EVENT::ITEM)==12 && events["UNOVA"]==marks+[EVENT::DONE],"missing 10 Ultra Balls")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk
    current=$PokemonGlobal.blue_regions
    QA.require!($bag.quantity(EVENT::ITEM)==12 && current.fetch("field_events").fetch("UNOVA")==marks+[EVENT::DONE],
      "Juniper reward replayed after reopening")
    QA.cross(scene,OUT)
    QA.require!(QA.position==[4038,21,36] && $game_map.events.size==1 &&
      [2,4,6,8].none? { |dir| $game_map.passableStrict?(0,13,dir) },"wrong Nimbasa arrival or Route 5 opened")
    current["current"]="KANTO"
    current.fetch("field_events").delete("UNOVA")
    QA.cross(scene,RETURN)
    QA.require!(QA.position==[4049,21,1] && Dir.empty?(saves),"unsafe return or save created")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:10:3:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNimbasaJuniperNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNimbasaJuniperNoModal)
  PluginManager.runPlugins
  BlueUnovaNimbasaJuniperQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
