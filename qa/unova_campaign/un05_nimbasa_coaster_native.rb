module BlueUnovaNimbasaCoasterQA
  QA=BlueMapIDComposedQA
  C=BlueUnovaNimbasaCoaster
  RIDES=[
    [1,[10,30],[16,29]], [4,[22,25],[30,24]], [7,[36,20],[27,14]], [9,[22,11],[14,8]],
    [10,[14,9],[23,11]], [8,[28,14],[35,20]], [5,[29,24],[21,25]], [2,[15,29],[9,30]]
  ].map { |id,pos,land| {"source"=>4039,"event"=>id,"threshold"=>pos,"destination"=>4039,"arrival"=>land}.freeze }.freeze
  def self.inert(trigger,next_direction)
    QA.start_door(trigger)
    it=QA.start_interpreter(trigger.fetch("event"))
    deadline=System.uptime+10
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"inactive fixture triggered a ride")
      Graphics.update if it.running?
    end
    QA.step(next_direction)
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-coaster-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-coaster-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4039) && ![4038,4040,4049,4050].any? { |n| infos.key?(n) },
      "wrong gym fixture")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4039,7,34]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    region=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=region
    QA.require!(BlueRegions.award(region,"UNOVA","INSECT"),"Insect fixture not available")
    inert(RIDES[0],4)
    flags=region.fetch("field_events")
    flags["UNOVA"]=[C::READY]
    travel=[QA.cross(scene,RIDES[0])]
    inert(RIDES[1],4)
    a={"source"=>4039,"event"=>3,"threshold"=>C::SWITCHES.fetch(:a)}
    b={"source"=>4039,"event"=>6,"threshold"=>C::SWITCHES.fetch(:b)}
    inert(a,2)
    inert(a,2)
    QA.require!(flags["UNOVA"]==[C::READY,C::MARKS[:a]],"switch A repeated or advanced B")
    travel << QA.cross(scene,RIDES[1])
    inert(RIDES[2],4)
    region["current"]="KANTO"
    inert(b,2)
    QA.require!(flags["UNOVA"]==[C::READY,C::MARKS[:a]],"switch B borrowed a different region")
    region["current"]="UNOVA"
    inert(b,2)
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(region))
    QA.require!($PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")==[C::READY,C::MARKS[:a],C::MARKS[:b]],
       "switches lost after reopening")
    travel << QA.cross(scene,RIDES[2])
    travel << QA.cross(scene,RIDES[3])
    QA.path_to([10,5]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4039,10,5] && $game_map.events.size==10,"wrong Elesa marker or unexpected event")
    $PokemonGlobal.blue_regions["current"]="KANTO"
    $PokemonGlobal.blue_regions.fetch("field_events").delete("UNOVA")
    RIDES[4..].each { |ride| travel << QA.cross(scene,ride) }
    QA.require!(travel.size==8 && QA.position==[4039,9,30] && Dir.empty?(saves),
      "coaster safe reverse route missing")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n8:4:2:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNimbasaCoasterNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNimbasaCoasterNoModal)
  PluginManager.runPlugins
  BlueUnovaNimbasaCoasterQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
