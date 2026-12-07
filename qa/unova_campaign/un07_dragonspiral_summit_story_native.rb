module BlueUnovaDragonspiralStory
  SUMMIT="DRAGONSPIRAL_N_FOUND_AT_SUMMIT".freeze
  RELIC_CUE="DRAGONSPIRAL_ALDER_SUGGESTED_RELIC_CASTLE".freeze
  LINES=["N: Você também sentiu? O poder antigo despertou nesta torre.",
         "N: Se quiser me impedir, procure a outra parte da história de Unova."].freeze
  ALDER="Alder: O Castelo das Relíquias guarda parte dessa história. Vou procurar lá."
  def self.emit(mid,stand,before,mark,lines)
    return false if @busy || $DEBUG || !$game_map || $game_map.map_id!=mid || !$game_player ||
      [$game_player.x,$game_player.y]!=stand || $game_player.direction!=8
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
    f=state.fetch("field_events")
    found=f.fetch("UNOVA",[])
    return false if found.include?(mark) || (before && !found.include?(before))
    @busy=true
    begin
      lines.each { |line| pbMessage(line) }
      f["UNOVA"]=found+[mark]
      true
    ensure
      @busy=false
    end
  end
  def self.summit; emit(4017,[29,40],nil,SUMMIT,LINES); end
  def self.alder; emit(4024,[21,3],SUMMIT,RELIC_CUE,[ALDER]); end
end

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
  def self.speak(event_id,target)
    QA.path_to(target).each { |step| QA.step(step) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(event_id).starting,"White story actor was unreachable")
    it=QA.start_interpreter(event_id)
    deadline=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"story unexpectedly moved the player")
      Graphics.update if it.running?
    end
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
    $blue_unova_dragonspiral_story=[]
    def BlueUnovaDragonspiralStory.pbMessage(line); $blue_unova_dragonspiral_story<<line; end
    speak(2,[21,3])
    QA.require!($blue_unova_dragonspiral_story.empty?,"Alder prompted Relic Castle before the summit")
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
    state["current"]="KANTO"
    speak(14,[29,40])
    QA.require!($blue_unova_dragonspiral_story.empty?,"other region borrowed N's story")
    state["current"]="UNOVA"
    speak(14,[29,40])
    speak(14,[29,40])
    stage=BlueUnovaDragonspiralStory
    flags=state.fetch("field_events")
    QA.require!(QA.position==[4017,29,40] && flags["UNOVA"]==[stage::SUMMIT] &&
      $blue_unova_dragonspiral_story==stage::LINES,"N scene duplicated or fixed the dragon")
    descending=LEVELS.reverse.map { |id,_,_,point,land| QA.cross(scene,edge(id+1,point,land)) }
    down=QA.cross(scene,DOWN)
    begin
      QA.path_to([24,16])
      raise "the separated lower landing can be reached without the stair"
    rescue RuntimeError=>e
      raise unless e.message.include?("Sem caminho")
    end
    back=QA.cross(scene,OUT)
    transfers=[there,up,*climbing,*descending,down,back]
    QA.require!(transfers.size==14 && transfers.all? { |row| row.fetch("steps")>0 },
      "summit story changed the native transfer count: #{transfers.inspect}")
    QA.require!(QA.position==[4024,20,1],"summit story returned to unexpected position #{QA.position.inspect}")
    QA.require!((Dir.children(save_path)-["Auto 1.rxdata"]).empty?,
      "unexpected scratch slot from summit transfers #{Dir.children(save_path).sort.inspect}")
    speak(2,[21,3])
    speak(2,[21,3])
    QA.require!($PokemonGlobal.blue_regions.equal?(state) && flags["UNOVA"]==[stage::SUMMIT,stage::RELIC_CUE] &&
      $blue_unova_dragonspiral_story==stage::LINES+[stage::ALDER] &&
      (Dir.children(save_path)-["Auto 1.rxdata"]).empty?,
      "Alder's cue duplicated, interrupted the route, or wrote unwanted flags")
    autosave=File.join(save_path,"Auto 1.rxdata")
    QA.require!(!File.exist?(autosave) || File.size(autosave)>0,"empty disposable autosave")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n6:6|14|2:1|"+Dir.children(save_path).length.to_s)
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
