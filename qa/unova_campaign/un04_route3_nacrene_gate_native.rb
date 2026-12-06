module BlueUnovaRoute3NacreneQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaWellspringReturn
  OUT={"source"=>4048,"event"=>1,"threshold"=>[12,0],"destination"=>4076,"arrival"=>[13,22]}.freeze
  RETURN={"source"=>4076,"event"=>1,"threshold"=>[13,23],"destination"=>4048,"arrival"=>[12,1]}.freeze

  WEST={"source"=>4048,"event"=>3,"threshold"=>[0,17],"destination"=>4035,"arrival"=>[40,17]}.freeze
  OUTFROM_NACRENE={"source"=>4035,"event"=>1,"threshold"=>[41,17],"destination"=>4048,"arrival"=>[1,17]}.freeze
  def self.deny_nacrene
    QA.start_door(WEST)
    interpreter=QA.start_interpreter(3)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"locked west gate transferred")
      Graphics.update if interpreter.running?
    end
    QA.require!(QA.position==[4048,0,17],"blocked crossing unexpectedly changed route")
    QA.step(6)
  end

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
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-return-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-return-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4048,4076,4035].all? { |n| infos.key?(n) } &&
      ![4002,4036,4037,4040,4044,4066,4078].any? { |n| infos.key?(n) },"wrong isolated map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4048,38,14]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    def BlueUnovaWellspringReturn.pbMessage(*); end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO") && GameData::Item.exists?(EVENT::ITEM),
                "fixture progress or Heal Ball missing")
    marks=EVENT::REQUIRED[0...-1]
    events=state.fetch("field_events")
    events["UNOVA"]=marks.dup
    QA.require!($bag.add_all(EVENT::ITEM,2),"unable to test existing stock")
    deny_nacrene
    QA.cross(scene,OUT)
    QA.require!(QA.position==[4076,13,22] && $game_map.events.size==1,"wrong cave fixture")
    marks << EVENT::REQUIRED.last
    events["UNOVA"]=marks.dup
    QA.cross(scene,RETURN)
    deny_nacrene
    talk
    QA.require!($bag.quantity(EVENT::ITEM)==5 && events["UNOVA"]==marks+[EVENT::DONE],"reward did not stamp return")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    $PokemonGlobal.blue_regions["current"]="KANTO"
    deny_nacrene
    $PokemonGlobal.blue_regions["current"]="UNOVA"
    QA.cross(scene,WEST)
    QA.require!(QA.position==[4035,40,17] && $game_map.events.size==1 &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(0,17,d) },"unsafe Nacrene arrival or Pinwheel opened")
    $PokemonGlobal.blue_regions["current"]="KANTO"
    $PokemonGlobal.blue_regions.fetch("field_events").delete("UNOVA")
    QA.cross(scene,OUTFROM_NACRENE)
    QA.require!(QA.position==[4048,1,17] && !$game_map.events.values.any?(&:starting) &&
       Dir.empty?(saves) && $bag.quantity(EVENT::ITEM)==5,"no safe unconditional return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n4:3:3:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRoute3NacreneNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRoute3NacreneNoModal)
  PluginManager.runPlugins
  BlueUnovaRoute3NacreneQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
