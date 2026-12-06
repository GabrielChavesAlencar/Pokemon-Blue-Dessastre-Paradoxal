module BlueUnovaCasteliaIntroQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaCasteliaIntro

  def self.act(index)
    QA.path_to(EVENT::POINTS.fetch(index)).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    id=index+1
    QA.require!($game_map.events.fetch(id).starting,"did not face the proper Castelia actor")
    it=QA.start_interpreter(id)
    deadline=System.uptime+20
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"unexpected Castelia transfer")
      Graphics.update if it.running?
    end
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
    QA.require!(infos.size==208 && infos.key?(4010) && ![4011,4035,4040,4044,4065].any? { |n| infos.key?(n) },
      "wrong Castelia scene fixture")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4010,46,10]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"can't set Basic control")
    events=state.fetch("field_events")
    pre=[BlueUnovaPinwheelGate::THEFT,BlueUnovaPinwheelGate::PLAN]
    events["UNOVA"]=pre.dup
    $blue_castelia_lines=[]
    def BlueUnovaCasteliaIntro.pbMessage(line); $blue_castelia_lines << line; end
    act(0)
    QA.require!($blue_castelia_lines.empty?,"gym introduction before restitution")
    pre << "PINWHEEL_DRAGON_SKULL_RETURNED"
    events["UNOVA"]=pre.dup
    act(1)
    QA.require!($blue_castelia_lines.empty?,"pier report before Burgh sends you")
    act(0)
    QA.require!($blue_castelia_lines==EVENT::LINES[0] && events["UNOVA"]==pre+[EVENT::INTRO],
      "start cue failed")
    state["current"]="KANTO"
    act(1)
    QA.require!($blue_castelia_lines.size==2 && !events["UNOVA"].include?(EVENT::PIER),"played outside Unova")
    state["current"]="UNOVA"
    act(1)
    QA.require!($blue_castelia_lines==EVENT::LINES.flatten && events["UNOVA"]==pre+[EVENT::INTRO,EVENT::PIER],
      "Prime Pier report failed")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    act(0)
    act(1)
    QA.require!($blue_castelia_lines.size==5 && $game_map.events.size==2 && Dir.empty?(saves) &&
      $PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")==pre+[EVENT::INTRO,EVENT::PIER] &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(47,10,d) },"replay, reward or access unexpectedly changed")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:5:3:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaCasteliaIntroNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaCasteliaIntroNoModal)
  PluginManager.runPlugins
  BlueUnovaCasteliaIntroQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
