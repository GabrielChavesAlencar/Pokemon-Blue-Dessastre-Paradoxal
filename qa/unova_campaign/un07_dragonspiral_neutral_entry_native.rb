module BlueUnovaDragonspiralVestibule
  QA=BlueMapIDComposedQA
  IN={"source"=>4024,"event"=>1,"threshold"=>[20,0],"destination"=>4017,"arrival"=>[8,32]}.freeze
  OUT={"source"=>4017,"event"=>1,"threshold"=>[8,33],"destination"=>4024,"arrival"=>[20,1]}.freeze
  def self.open?
    return false if $DEBUG || QA.position!=[4024,20,0]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
  end
  def self.closed
    QA.start_door(IN)
    event=QA.start_interpreter(1)
    until_at=System.uptime+4
    while event.running?
      event.update
      QA.require!(!$game_temp.player_transferring && System.uptime<until_at,"vestibule opened early or for another region")
      Graphics.update if event.running?
    end
    QA.require!(QA.position==[4024,20,0],"closed entry moved the player")
    QA.step(2)
  end
  def self.prove(profile)
    save_path=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(save_path),"scratch save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,save_path.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-dragonspiral-entry-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-dragonspiral-entry-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4024,4017].all? { |n| infos.key?(n) } &&
       ![4025,4034,4040,4041,4045,4053,4068,4069].any? { |n| infos.key?(n) },"unexpected Dragonspiral fixture maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4024,22,6]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    closed
    QA.require!(BlueRegions.award(state,"UNOVA","FREEZE"),"Freeze antecedent unavailable")
    state["current"]="KANTO"
    closed
    state["current"]="UNOVA"
    there=QA.cross(scene,IN)
    QA.path_to([13,20]).each { |step| QA.step(step) }
    begin
      QA.path_to([24,16])
      raise "the sealed lower landing can be reached by walking"
    rescue RuntimeError=>e
      raise unless e.message.include?("Sem caminho")
    end
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    back=QA.cross(scene,OUT)
    QA.require!(there.fetch("steps")>0 && back.fetch("steps")>0 && QA.position==[4024,20,1] && Dir.empty?(save_path),
      "the unmarked player could not return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n0:1:2|2|"+Dir.children(save_path).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaDragonspiralVestibuleNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaDragonspiralVestibuleNoModal)
  PluginManager.runPlugins
  BlueUnovaDragonspiralVestibule.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
