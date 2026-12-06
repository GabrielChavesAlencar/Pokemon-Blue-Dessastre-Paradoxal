module BlueUnovaCasteliaApproachQA
  QA=BlueMapIDComposedQA
  IN={"source"=>4065,"event"=>1,"threshold"=>[51,9],"destination"=>4010,"arrival"=>[46,10]}.freeze
  BACK={"source"=>4010,"event"=>1,"threshold"=>[47,10],"destination"=>4065,"arrival"=>[50,9]}.freeze
  def self.deny
    QA.start_door(IN)
    it=QA.start_interpreter(1)
    deadline=System.uptime+3
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"locked Castelia threshold transferred")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[4065,51,9],"blocked Castelia entry changed map")
    QA.step(4)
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
    QA.require!(infos.size==209 && [4065,4010].all? { |id| infos.key?(id) } &&
      ![4011,4035,4040,4044,4048,4076].any? { |n| infos.key?(n) },"wrong isolated Castelia map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4065,50,9]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    GameData::Item.register({id: :UNOVA_QA_DRAGON_SKULL,real_name:"Caveira de Dragão (QA)",pocket:8,price:0,
                              flags:["KeyItem"],consumable:false,real_description:"Peça do museu de Nacrene."})
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","BASIC"),"couldn't initialize Basic fixture")
    events=state.fetch("field_events")
    events["UNOVA"]=[BlueUnovaPinwheelGate::THEFT,BlueUnovaPinwheelGate::PLAN]
    deny
    events["UNOVA"] << "PINWHEEL_DRAGON_SKULL_RETURNED"
    state["current"]="KANTO"
    deny
    state["current"]="UNOVA"
    QA.require!($bag.add_all(:UNOVA_QA_DRAGON_SKULL,1),"couldn't set contradictory possession control")
    deny
    QA.require!($bag.remove_all(:UNOVA_QA_DRAGON_SKULL,1),"couldn't set verified return control")
    QA.cross(scene,IN)
    QA.require!($game_map.events.size==1,"Castelia interior/scene already installed")
    distances=[]
    [[10,16],[31,32],[17,16],[10,16]].each do |target|
      route=QA.path_to(target)
      route.each { |d| QA.step(d) }
      distances << route.length
      QA.require!(QA.position==[4010,*target] && !$game_map.events.values.any?(&:starting),"wrong inert story marker")
    end
    state["current"]="KANTO"
    events.delete("UNOVA")
    QA.cross(scene,BACK)
    QA.require!(QA.position==[4065,50,9] && Dir.empty?(saves) &&
      distances==[42,37,30,7] && !$game_map.events.values.any?(&:starting),"wrong city walk or safe return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:3:42:37:30:7")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaCasteliaApproachNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaCasteliaApproachNoModal)
  PluginManager.runPlugins
  BlueUnovaCasteliaApproachQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
