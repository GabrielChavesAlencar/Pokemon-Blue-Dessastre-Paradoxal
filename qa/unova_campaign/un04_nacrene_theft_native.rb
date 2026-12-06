module BlueUnovaNacreneTheftQA
  QA=BlueMapIDComposedQA
  TRAVEL=[
    {"source"=>4035,"event"=>1,"threshold"=>[20,8],"destination"=>4037,"arrival"=>[15,20]},
    {"source"=>4037,"event"=>2,"threshold"=>[15,0],"destination"=>4036,"arrival"=>[15,26]},
    {"source"=>4036,"event"=>1,"threshold"=>[15,27],"destination"=>4037,"arrival"=>[15,1]},
    {"source"=>4037,"event"=>1,"threshold"=>[15,21],"destination"=>4035,"arrival"=>[20,9]}
  ].freeze
  EVENT=BlueUnovaNacreneTheft

  def self.act(id,point)
    QA.path_to(point).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(id).starting,"wrong action target")
    it=QA.start_interpreter(id)
    deadline=System.uptime+20
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"story unexpectedly transferred")
      Graphics.update if it.running?
    end
  end

  def self.exhibit_hidden?
    $game_map.events.fetch(EVENT::EXHIBIT).instance_variable_get(:@erased)==true
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-theft-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-theft-regions.rb",Dir.pwd)
    Game_Map.prepend(EVENT::ScratchMapHook)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4035,4037].all? { |n| infos.key?(n) } &&
      ![4002,4036,4040,4044,4048,4076].any? { |n| infos.key?(n) },"wrong isolated map index")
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
    QA.require!(BlueRegions.award(state,"UNOVA","TRIO"),"could not seed Trio")
    events=state.fetch("field_events")
    events["UNOVA"]=[EVENT::LENORA]
    $blue_theft_lines=[]
    def BlueUnovaNacreneTheft.pbMessage(line); $blue_theft_lines << line; end
    act(2,EVENT::BURGH_APPROACH)
    QA.require!($blue_theft_lines.empty? && !events["UNOVA"].include?(EVENT::BURGH),"plan before theft")
    QA.cross(scene,TRAVEL[0])
    act(3,EVENT::EXHIBIT_APPROACH)
    QA.require!($blue_theft_lines.empty? && !exhibit_hidden?,"theft before Basic")
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"could not seed actual regional Basic")
    events["UNOVA"]=[]
    act(3,EVENT::EXHIBIT_APPROACH)
    QA.require!($blue_theft_lines.empty? && !exhibit_hidden?,"theft before Lenora victory")
    events["UNOVA"]=[EVENT::LENORA]
    act(3,EVENT::EXHIBIT_APPROACH)
    QA.require!($blue_theft_lines.size==2 && exhibit_hidden? &&
      events["UNOVA"]==[EVENT::LENORA,EVENT::WITNESS],"theft not applied once")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    act(3,EVENT::EXHIBIT_APPROACH)
    QA.require!($blue_theft_lines.size==2,"theft repeated")
    QA.cross(scene,TRAVEL[3])
    act(2,EVENT::BURGH_APPROACH)
    act(2,EVENT::BURGH_APPROACH)
    current=$PokemonGlobal.blue_regions.fetch("field_events").fetch("UNOVA")
    QA.require!($blue_theft_lines.size==3 && current==[EVENT::LENORA,EVENT::WITNESS,EVENT::BURGH],
      "plan didn't persist once after theft")
    QA.cross(scene,TRAVEL[0])
    QA.require!(exhibit_hidden? && !$game_map.events.values.any?(&:starting) && Dir.empty?(saves),
      "exhibit visible again after reload or test wrote save")
    QA.cross(scene,TRAVEL[3])
    QA.require!([[0,17],[41,17]].all? { |pt| [2,4,6,8].none? { |d| $game_map.passableStrict?(*pt,d) } },
      "forest or Route 3 exit opened in this story-only recorte")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:3:4:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNacreneTheftNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNacreneTheftNoModal)
  PluginManager.runPlugins
  BlueUnovaNacreneTheftQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
