module BlueUnovaWellspringReturnQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaWellspringReturn
  OUT={"source"=>4048,"event"=>1,"threshold"=>[12,0],"destination"=>4076,"arrival"=>[13,22]}.freeze
  RETURN={"source"=>4076,"event"=>1,"threshold"=>[13,23],"destination"=>4048,"arrival"=>[12,1]}.freeze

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
    QA.require!(infos.size==209 && [4048,4076].all? { |n| infos.key?(n) } &&
      ![4002,4035,4040,4066,4078].any? { |n| infos.key?(n) },"wrong isolated map index")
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
    talk
    QA.require!($bag.quantity(EVENT::ITEM)==2 && events["UNOVA"]==marks,"gave reward before native double")
    QA.cross(scene,OUT)
    QA.require!($game_map.events.size==1 && QA.position==[4076,13,22],"unexpected live fight or cave arrival in return-only fixture")
    # The two actual Plasma outcomes are separately proven; just seed the last flag here.
    marks << EVENT::REQUIRED.last
    events["UNOVA"]=marks.dup
    QA.cross(scene,RETURN)
    state["current"]="KANTO"
    talk
    QA.require!($bag.quantity(EVENT::ITEM)==2 && events["UNOVA"]==marks,"gave reward outside Unova")
    state["current"]="UNOVA"
    bagclass=$bag.singleton_class
    observer=Module.new do
      def add_all(item,quantity=1)
        return false if $blue_unova_reward_capacity_test && item==:HEALBALL
        super
      end
    end
    bagclass.prepend(observer)
    $blue_unova_reward_capacity_test=true
    talk
    $blue_unova_reward_capacity_test=false
    QA.require!($bag.quantity(EVENT::ITEM)==2 && events["UNOVA"]==marks,"failed reward advanced or partially paid")
    talk
    QA.require!($bag.quantity(EVENT::ITEM)==5 && events["UNOVA"]==marks+[EVENT::DONE],"missing native bag delta of three")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    talk
    persisted=$PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")
    QA.require!($bag.quantity(EVENT::ITEM)==5 && persisted==marks+[EVENT::DONE] && Dir.empty?(saves) &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(0,17,d) },"duplicate reward, unexpected save or Nacrene opening")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:3:3:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaWellspringReturnNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaWellspringReturnNoModal)
  PluginManager.runPlugins
  BlueUnovaWellspringReturnQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
