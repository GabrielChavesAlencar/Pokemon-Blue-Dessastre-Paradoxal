module BlueUnovaDragonspiralVestibule
  QA=BlueMapIDComposedQA
  IN={"source"=>4024,"event"=>1,"threshold"=>[20,0],"destination"=>4017,"arrival"=>[8,32]}.freeze
  OUT={"source"=>4017,"event"=>1,"threshold"=>[8,33],"destination"=>4024,"arrival"=>[20,1]}.freeze
  UP={"source"=>4017,"event"=>2,"threshold"=>[13,20],"destination"=>4017,"arrival"=>[24,16]}.freeze
  DOWN={"source"=>4017,"event"=>3,"threshold"=>[23,17],"destination"=>4017,"arrival"=>[12,20]}.freeze
  LEVELS=[
    [4,[34,7],[46,16],[45,16],[33,7]],
    [6,[55,7],[62,18],[61,18],[54,7]],
    [8,[72,10],[48,37],[47,38],[71,10]],
    [10,[55,27],[64,46],[63,47],[54,27]],
    [12,[73,34],[15,52],[13,53],[72,34]],
  ].freeze
  def self.upper?(index)
    return false if $DEBUG || QA.position!=[4017,*LEVELS.fetch(index)[1]]
    s=BlueUnovaFennelCut.regional_state
    s && BlueRegions.local_achievements(s,"UNOVA").include?("FREEZE")
  end
  def self.edge(id,point,landing)
    {"source"=>4017,"event"=>id,"threshold"=>point,"destination"=>4017,"arrival"=>landing}
  end
  def self.stair?
    return false if $DEBUG || QA.position!=[4017,13,20]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
  end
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
    begin
      QA.path_to([24,16])
      raise "lower landing can be reached on foot"
    rescue RuntimeError=>e
      raise unless e.message.include?("Sem caminho")
    end
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    QA.start_door(UP)
    landing=QA.start_interpreter(2)
    limit=System.uptime+4
    while landing.running?
      landing.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"stair let an unqualified player ascend")
      Graphics.update if landing.running?
    end
    QA.require!(QA.position==[4017,13,20],"blocked stair moved the player")
    QA.step(2)
    $PokemonGlobal.blue_regions=state
    up=QA.cross(scene,UP)
    climbing=LEVELS.map { |id,point,land,_,_| QA.cross(scene,edge(id,point,land)) }
    QA.path_to([29,40]).each { |step| QA.step(step) }
    QA.require!(QA.position==[4017,29,40] && state.fetch("field_events").fetch("UNOVA",[]).empty?,
      "summit walk triggered story or touched the dragon choice")
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    descending=LEVELS.reverse.map { |id,_,_,point,land| QA.cross(scene,edge(id+1,point,land)) }
    down=QA.cross(scene,DOWN)
    begin
      QA.path_to([24,16])
      raise "the separated lower landing can be reached without the stair"
    rescue RuntimeError=>e
      raise unless e.message.include?("Sem caminho")
    end
    $PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
    back=QA.cross(scene,OUT)
    QA.require!([there,up,*climbing,*descending,down,back].all? { |row| row.fetch("steps")>0 } && QA.position==[4024,20,1] && Dir.empty?(save_path),
      "the unmarked player could not return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n6:6|14|"+Dir.children(save_path).length.to_s)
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
