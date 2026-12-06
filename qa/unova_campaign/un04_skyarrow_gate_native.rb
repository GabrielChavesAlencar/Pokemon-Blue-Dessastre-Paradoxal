module BlueUnovaSkyarrowGateQA
  QA=BlueMapIDComposedQA
  EVENT=BlueUnovaPinwheelSkull
  GATE=BlueUnovaPinwheelGate

  def self.act(index)
    QA.path_to(EVENT::POINTS.fetch(index)).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    id=index+1
    QA.require!($game_map.events.fetch(id).starting,"quest actor not started")
    it=QA.start_interpreter(id)
    deadline=System.uptime+20
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"quest event timed out or transferred")
      Graphics.update if it.running?
    end
  end

  OUT={"source"=>4044,"event"=>4,"threshold"=>[20,0],"destination"=>4065,"arrival"=>[1,9]}.freeze
  BACK={"source"=>4065,"event"=>1,"threshold"=>[0,9],"destination"=>4044,"arrival"=>[20,1]}.freeze
  def self.deny
    QA.start_door(OUT)
    it=QA.start_interpreter(4)
    deadline=System.uptime+3
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"bridge opened before valid restitution")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[4044,20,0],"blocked north changed map")
    QA.step(2)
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
    QA.require!(infos.size==209 && [4044,4065].all? { |id| infos.key?(id) } && ![4010,4035,4040,4048].any? { |n| infos.key?(n) },
      "wrong isolated forest quest")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4044,20,1]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(GameData::Item.exists?(EVENT::MOON) && !GameData::Item.exists?(:DRAGONSKULL) &&
      !GameData::Item.exists?(EVENT::SKULL),"stock item catalog changed")
    GameData::Item.register({id:EVENT::SKULL,real_name:"Caveira de Dragão (QA)",pocket:8,price:0,
                            flags:["KeyItem"],consumable:false,real_description:"Peça do museu de Nacrene."})
    QA.require!(GameData::Item.get(EVENT::SKULL).is_key_item?,"quest item isn't key")
    $blue_skull_lines=[]
    def BlueUnovaPinwheelSkull.pbMessage(line); $blue_skull_lines << line; end
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"Basic state missing")
    events=state.fetch("field_events")
    pre=[GATE::THEFT,GATE::PLAN]+BlueUnovaPinwheelGrunts::STEPS.map { |step| BlueUnovaPinwheelGrunts.flag(step) }
    pre += [EVENT::HELD,EVENT::GORM]
    events["UNOVA"]=pre.dup
    QA.require!(GATE.restore($game_map) && $bag.add_all(EVENT::SKULL,1) && $bag.add_all(EVENT::MOON,2),
                "failed to build guarded return fixture")
    deny
    act(2)
    QA.require!($bag.quantity(EVENT::SKULL)==0 && $bag.quantity(EVENT::MOON)==3 &&
      events["UNOVA"]==pre+[EVENT::RETURNED] && $blue_skull_lines.size==1,"real restitution missing")
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
    $PokemonGlobal.blue_regions["current"]="KANTO"
    deny
    $PokemonGlobal.blue_regions["current"]="UNOVA"
    QA.cross(scene,OUT)
    QA.require!(QA.position==[4065,1,9] && $game_map.events.size==1 &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(51,9,d) },"unsafe bridge or Castelia open")
    to=QA.path_to([29,10])
    to.each { |d| QA.step(d) }
    back=QA.path_to([1,9])
    back.each { |d| QA.step(d) }
    $PokemonGlobal.blue_regions["current"]="KANTO"
    $PokemonGlobal.blue_regions.fetch("field_events").delete("UNOVA")
    QA.cross(scene,BACK)
    QA.require!(QA.position==[4044,20,1] && !$game_map.events.values.any?(&:starting) && Dir.empty?(saves) &&
      to.length==29 && back.length==29,"bridge failed unrestricted return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:2:29:29:1")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaSkyarrowGateNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaSkyarrowGateNoModal)
  PluginManager.runPlugins
  BlueUnovaSkyarrowGateQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
