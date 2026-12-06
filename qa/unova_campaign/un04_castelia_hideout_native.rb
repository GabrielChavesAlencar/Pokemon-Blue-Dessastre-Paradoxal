module BlueUnovaCasteliaHideoutQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaCasteliaHideout
  IN={"source"=>4010,"event"=>1,"threshold"=>[17,16],"destination"=>4010,"arrival"=>[17,52]}.freeze
  BACK={"source"=>4010,"event"=>2,"threshold"=>[17,53],"destination"=>4010,"arrival"=>[17,17]}.freeze

  def self.interpret(id)
    it=QA.start_interpreter(id)
    deadline=System.uptime+20
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected transfer or event timeout")
      Graphics.update if it.running?
    end
  end

  def self.act(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"no interaction with expected actor")
    interpret(id)
  end

  def self.pickup
    QA.start_door({"source"=>4010,"event"=>4,"threshold"=>[23,49]})
    interpret(4)
    QA.step(2)
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-castelia-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-castelia-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4010) && ![4011,4035,4040,4044,4065].any? { |id| infos.key?(id) },
      "new city MapID or other fixture unexpectedly mounted")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4010,46,10]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"couldn't prepare local Basic")
    all=state.fetch("field_events")
    pre=[BlueUnovaPinwheelGate::THEFT,BlueUnovaPinwheelGate::PLAN,BlueUnovaCasteliaIntro::INTRO,
         BlueUnovaCasteliaIntro::PIER]
    all["UNOVA"]=pre.dup
    $blue_castelia_hideout_lines=[]
    def BlueUnovaCasteliaHideout.pbMessage(line); $blue_castelia_hideout_lines << line; end
    QA.require!($bag.add_all(:YACHEBERRY,2) && $bag.add_all(:SMOKEBALL,2),"cannot test inventory delta")
    partner=Pokemon.new(:SNIVY,20)
    $player.party.replace([partner])
    QA.start_door(IN)
    interpret(1)
    QA.require!(QA.position==[4010,17,16] && !all["UNOVA"].include?(EVENT::RESCUE),
      "entered hideout before beating the guard")
    QA.step(2)
    pre << EVENT::RAID
    all["UNOVA"]=pre.dup
    act(5,[31,32])
    QA.require!($bag.quantity(:YACHEBERRY)==2 && $blue_castelia_hideout_lines.empty?,"Iris granted item before Munna")
    QA.cross(scene,IN)
    pickup
    QA.require!($bag.quantity(:SMOKEBALL)==2 && all["UNOVA"]==pre,"floor item before Munna")
    act(3,[17,45])
    QA.require!(all["UNOVA"]==pre+[EVENT::RESCUE] && $blue_castelia_hideout_lines.size==3 &&
      $player.party==[partner],"Munna scene added Pokemon or did not mark the rescue")
    pickup
    QA.require!($bag.quantity(:SMOKEBALL)==3,"Smoke Ball wasn't added once")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    pickup
    act(3,[17,45])
    QA.cross(scene,BACK)
    act(5,[31,32])
    act(5,[31,32])
    marks=$PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")
    QA.require!($bag.quantity(:YACHEBERRY)==3 && $bag.quantity(:SMOKEBALL)==3 &&
      $blue_castelia_hideout_lines.size==4 && $player.party==[partner] && Dir.empty?(saves) &&
      marks==pre+[EVENT::RESCUE,EVENT::BALL,EVENT::YACHE],"items or scene replayed, or party/save changed")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:3:4:1:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaCasteliaHideoutNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaCasteliaHideoutNoModal)
  PluginManager.runPlugins
  BlueUnovaCasteliaHideoutQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
