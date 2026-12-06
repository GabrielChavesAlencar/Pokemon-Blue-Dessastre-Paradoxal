module BlueUnovaStriatonGateQA
  QA=BlueMapIDComposedQA
  FORWARD={"source"=>4047,"event"=>1,"threshold"=>[12,0],"destination"=>4066,"arrival"=>[12,26]}.freeze
  RETURN={"source"=>4066,"event"=>1,"threshold"=>[12,27],"destination"=>4047,"arrival"=>[12,1]}.freeze
  def self.deny
    QA.start_door(FORWARD)
    interpreter=QA.start_interpreter(1)
    deadline=System.uptime+3
    while interpreter.running?
      interpreter.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"closed gate transferred")
      Graphics.update if interpreter.running?
    end
    QA.require!(QA.position==[4047,12,0],"blocked approach stepped into Striaton")
    QA.step(2)
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4047,4066].all? { |n| infos.key?(n) } &&
      ![4040,4018,4067,4002].any? { |n| infos.key?(n) },"wrong scratch map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4047,12,1]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    n=BlueUnovaFirstN::DONE
    b=BlueUnovaRoute2Bianca::DONE
    [{},{b=>true},{n=>true,b=>false}].each do |control|
      $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,control)
      deny
    end
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{n=>true,b=>true})
    out=QA.cross(scene,FORWARD)
    QA.require!(QA.position==[4066,12,26] && !$game_map.events.values.any?(&:starting),"wrong Striaton arrival")
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,nil)
    back=QA.cross(scene,RETURN)
    QA.require!(QA.position==[4047,12,1] && !$game_map.events.values.any?(&:starting) &&
      Dir.empty?(saves),"unsafe return or unexpected scratch save")
    QA.require!([out["steps"],back["steps"]]==[1,1],"wrong steps at seam")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:2:1:1")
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
  BlueUnovaStriatonGateQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  warn e.full_message
  exit! 1
end
exit
