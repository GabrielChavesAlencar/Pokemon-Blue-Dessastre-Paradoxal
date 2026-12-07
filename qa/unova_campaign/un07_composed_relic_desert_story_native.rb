module BlueUnovaRelicCastleStory
  REPORT="RELIC_GHETSIS_REPORTED_NO_STONE".freeze
  CALL="RELIC_JUNIPER_CALLED_AFTER_EXIT".freeze
  GHETSIS="Ghetsis: A relíquia que vocês procuram não está nestas ruínas."
  JUNIPER="Juniper: Voltem a Nacrene. Precisamos conversar diante do museu."
  def self.flags
    s=BlueUnovaFennelCut.regional_state
    return nil unless s && BlueRegions.local_achievements(s,"UNOVA").include?("FREEZE")
    f=s.fetch("field_events")
    f if f.fetch("UNOVA",[]).include?(BlueUnovaRelicCastleNeutral::CUE)
  end
  def self.at?(mid,x,y)
    !$DEBUG && $game_map && $game_map.map_id==mid && $game_player &&
      [$game_player.x,$game_player.y]==[x,y]
  end
  def self.enter?; at?(4016,22,0) && !flags.nil?; end
  def self.stamp(mark,before,line)
    f=flags
    return false if !f || @busy
    list=f.fetch("UNOVA",[])
    return false if list.include?(mark) || (before && !list.include?(before))
    @busy=true
    begin
      pbMessage(line)
      f["UNOVA"]=list+[mark]
      true
    ensure
      @busy=false
    end
  end
  def self.bottom
    return false unless at?(4046,30,4) && $game_player.direction==8
    stamp(REPORT,nil,GHETSIS)
  end
  def self.radio
    return false unless at?(4016,24,4)
    stamp(CALL,REPORT,JUNIPER)
  end
end

module BlueUnovaRelicCastleNeutral
  MID=4046
  CUE="DRAGONSPIRAL_ALDER_SUGGESTED_RELIC_CASTLE".freeze
  def self.open?(x,y)
    return false if $DEBUG || !$game_map || $game_map.map_id!=MID || !$game_player ||
      [$game_player.x,$game_player.y]!=[x,y]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(CUE)
  end
end

module BlueUnovaRelicCastleNeutralQA
  QA=BlueMapIDComposedQA
  LINKS=[
    [[15,44],[24,53]],
    [[23,54],[14,44]],
    [[34,42],[45,54]],
    [[44,55],[33,42]],
    [[57,43],[57,34]],
    [[56,35],[56,43]],
    [[71,24],[36,30]],
    [[35,31],[70,24]],
    [[48,20],[20,13]],
    [[19,14],[47,20]],
    [[68,34],[6,30]],
    [[5,31],[67,34]],
  ].each_with_index.map { |(at,to),i|
    {"source"=>4046,"destination"=>4046,"event"=>i+1,"threshold"=>at,"arrival"=>to}
  }.freeze
  def self.closed
    QA.start_door(LINKS[0])
    it=QA.start_interpreter(1)
    max=System.uptime+4
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"Victory Road accepted an unearned badge path")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[4046,15,44],"unqualified entrance moved the player")
    QA.step(2)
  end
  IN={"source"=>4016,"event"=>1,"threshold"=>[22,0],"destination"=>4046,"arrival"=>[8,57]}.freeze
  OUT={"source"=>4046,"event"=>13,"threshold"=>[8,59],"destination"=>4016,"arrival"=>[22,1]}.freeze
  RADIO={"source"=>4016,"event"=>2,"threshold"=>[24,4]}.freeze
  def self.story_event(id)
    i=QA.start_interpreter(id)
    deadline=System.uptime+5
    while i.running?
      i.update
      QA.require!(!$game_temp.player_transferring && System.uptime<deadline,"story attempted to replace journey")
      Graphics.update if i.running?
    end
  end
  def self.call
    QA.start_door(RADIO)
    story_event(2)
    QA.step(2)
  end
  def self.bottom
    QA.path_to([30,4]).each { |step| QA.step(step) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(14).starting,"Ghetsis could not be faced")
    story_event(14)
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-relic-castle-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-relic-castle-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4016,4046].all? { |n| infos.key?(n) } && ![4040,4041,4045,4055].any? { |n| infos.key?(n) },
      "fixture mounted more than Victory Road")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4016,22,32]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","FREEZE"),"missing Freeze antecedent")
    flags=state.fetch("field_events")
    flags["UNOVA"]=[]
    $blue_relic_lines=[]
    def BlueUnovaRelicCastleStory.pbMessage(line); $blue_relic_lines<<line; end
    call
    QA.start_door(IN)
    story_event(1)
    QA.require!(QA.position==[4016,22,0] && $blue_relic_lines.empty?,"Desert opened or Juniper called before Alder cue")
    QA.step(2)
    flags["UNOVA"]=[BlueUnovaRelicCastleNeutral::CUE]
    first=QA.cross(scene,IN)
    state["current"]="SINNOH"
    closed
    state["current"]="UNOVA"
    visits=[0,2,4,10,11,6,8].map { |i| QA.cross(scene,LINKS.fetch(i)) }
    bottom
    bottom
    story=BlueUnovaRelicCastleStory
    QA.require!(flags["UNOVA"]==[BlueUnovaRelicCastleNeutral::CUE,story::REPORT] &&
      $blue_relic_lines==[story::GHETSIS],"Relic Castle report duplicated or awarded the stone")
    [9,7,5,3,1].each { |i| visits<<QA.cross(scene,LINKS.fetch(i)) }
    back=QA.cross(scene,OUT)
    call
    call
    QA.require!(visits.size==12 && [first,*visits,back].all? { |proof| proof.fetch("steps")>0 } &&
      QA.position==[4016,24,5] && $PokemonGlobal.blue_regions.equal?(state) &&
      flags["UNOVA"]==[BlueUnovaRelicCastleNeutral::CUE,story::REPORT,story::CALL] &&
      $blue_relic_lines==[story::GHETSIS,story::JUNIPER] && (Dir.children(saves)-["Auto 1.rxdata"]).empty?,
      "Relic Castle and Desert report failed to share the same state")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n5:5:2|2|14|1:1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRelicCastleNeutralQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRelicCastleNeutralQANoModal)
  PluginManager.runPlugins
  BlueUnovaRelicCastleNeutralQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
