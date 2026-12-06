module BlueUnovaCasteliaSwitchesQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaCasteliaSwitches
  def self.press(index,side)
    plate=EVENT.plate(index,side)
    id=2*index+(side==:left ? 1 : 2)
    QA.start_door({"source"=>4011,"event"=>id,"threshold"=>plate})
    it=QA.start_interpreter(id)
    deadline=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"plate transferred or timed out")
      Graphics.update if it.running?
    end
    # Make it possible to walk on the same touch plate a second time.
    QA.step(2)
  end

  def self.gates(map)
    EVENT::ROWS.each_with_index.filter_map do |y,i|
      i if [2,4,6,8].any? { |d| map.passableStrict?(15,y,d) }
    end
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-castelia-gym-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-castelia-gym-regions.rb",Dir.pwd)
    Game_Map.prepend(EVENT::MapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4011) && ![4010,4035,4040,4044,4065].any? { |n| infos.key?(n) },
      "wrong gym scratch index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4011,15,46]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"couldn't seed Basic fixture")
    events=state.fetch("field_events")
    press(0,:left)
    QA.require!(events.fetch("UNOVA",[]).empty? && gates($game_map).empty?,"plates active before rescue")
    events["UNOVA"]=[EVENT::RESCUED]
    state["current"]="KANTO"
    press(0,:right)
    QA.require!(events["UNOVA"]==[EVENT::RESCUED] && gates($game_map).empty?,"borrowed another region access")
    state["current"]="UNOVA"
    marked=[]
    EVENT::ROWS.each_with_index do |_,i|
      left,right=(i.even? ? [:left,:right] : [:right,:left])
      press(i,left)
      marked<<EVENT.flag(i,left)
      QA.require!(gates($game_map)==(0...i).to_a && events["UNOVA"]==[EVENT::RESCUED,*marked],
                  "single switch opened gate or changed unrelated progress")
      press(i,left)
      QA.require!(gates($game_map)==(0...i).to_a && events["UNOVA"]==[EVENT::RESCUED,*marked],
                  "triggering the same plate twice opened a gate")
      press(i,right)
      marked<<EVENT.flag(i,right)
      QA.require!(gates($game_map)==(0..i).to_a && events["UNOVA"]==[EVENT::RESCUED,*marked],
                  "second distinct switch didn't open just one gate")
    end
    QA.path_to([15,4]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4011,15,4] && $game_map.events.size==12,"Burgh or another event installed")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    copy=Game_Map.new
    copy.setup(4011)
    QA.require!(gates(copy)==(0...6).to_a && Dir.empty?(saves),"gates reset or wrote save")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n12:6:8:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaCasteliaSwitchesNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaCasteliaSwitchesNoModal)
  PluginManager.runPlugins
  BlueUnovaCasteliaSwitchesQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
