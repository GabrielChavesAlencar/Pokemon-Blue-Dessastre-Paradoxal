module BlueUnovaRoute3WestQA
  QA=BlueMapIDComposedQA
  FORWARD={"source"=>4066,"event"=>1,"threshold"=>[0,14],"destination"=>4048,"arrival"=>[38,14]}.freeze
  RETURN={"source"=>4048,"event"=>1,"threshold"=>[39,14],"destination"=>4066,"arrival"=>[1,14]}.freeze
  def self.deny
    QA.start_door(FORWARD)
    interpreter=QA.start_interpreter(1)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"closed gate transferred")
      Graphics.update if interpreter.running?
    end
    QA.require!(QA.position==[4066,0,14],"blocked approach stepped into Striaton")
    QA.step(6)
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    raise "regional service already present" if defined?(BlueRegions) || defined?(BlueRegionData)
    mod=Module.new
    mod.const_set(:REGISTRY,load_data("Data/blue-unova-west-registry.dat"))
    Object.const_set(:BlueRegionData,mod)
    load File.expand_path("Data/blue-unova-west-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4048,4066].all? { |n| infos.key?(n) } &&
      ![4040,4047,4018,4067,4002].any? { |n| infos.key?(n) },"wrong scratch map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4066,1,14]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    controls=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=controls
    deny
    QA.require!(BlueRegions.award(controls,"UNOVA","TRIO"),"cannot set valid local control")
    deny
    local=[BlueUnovaFennelFollowup::RESCUED,BlueUnovaFennelFollowup::GEAR_DELIVERED]
    controls.fetch("field_events")["UNOVA"]=local
    controls["current"]="KANTO"
    deny
    controls["current"]="UNOVA"
    out=QA.cross(scene,FORWARD)
    QA.require!(QA.position==[4048,38,14] && !$game_map.events.values.any?(&:starting),"wrong Route 3 arrival")
    QA.require!([ [0,17], [12,0] ].all? { |pt|
        [2,4,6,8].none? { |direction| $game_map.passableStrict?(*pt,direction) }
      },"unproved Wellspring or Nacrene exit opened")
    controls.fetch("field_events").delete("UNOVA")
    back=QA.cross(scene,RETURN)
    QA.require!(QA.position==[4066,1,14] && !$game_map.events.values.any?(&:starting) &&
      Dir.empty?(saves),"unsafe return or unexpected scratch save")
    QA.require!([out["steps"],back["steps"]]==[1,1],"wrong steps at west seam")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:2:1:1:closed-north-west")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRoute2GateNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRoute2GateNoModal)
  PluginManager.runPlugins
  BlueUnovaRoute3WestQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
