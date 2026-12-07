module BlueUnovaRoute10BadgeGates
  BADGES=%w[TRIO BASIC INSECT BOLT QUAKE JET FREEZE LEGEND].freeze
  ROWS=[41,37,33,29,25,21,17,13].freeze
  MARKS=BADGES.map { |name| "ROUTE10_GATE_#{name}" }.freeze
  def self.press(i)
    return false if $DEBUG || !$game_map || $game_map.map_id!=4055 || !$game_player ||
      [$game_player.x,$game_player.y]!=[54,ROWS.fetch(i)+1]
    state=BlueUnovaFennelCut.regional_state
    return false unless state
    achievements=BlueRegions.local_achievements(state,"UNOVA")
    events=state.fetch("field_events")
    list=events.fetch("UNOVA",[])
    return false unless BADGES.first(i+1).all? { |badge| achievements.include?(badge) } &&
      MARKS.first(i).all? { |key| list.include?(key) } && !list.include?(MARKS.fetch(i))
    events["UNOVA"]=list+[MARKS.fetch(i)]
    $game_map.blue_unova_route10_open_row(ROWS.fetch(i))
    true
  end
  module Map
    def blue_unova_route10_open_row(y)
      (53..55).each { |x| @map.data[x,y,1]=0 } if map_id==4055
    end
  end
end
Game_Map.prepend(BlueUnovaRoute10BadgeGates::Map)

module BlueUnovaRoute10BadgeGatesQA
  QA=BlueMapIDComposedQA
  E=BlueUnovaRoute10BadgeGates
  def self.touch(i)
    QA.start_door({"source"=>4055,"event"=>i+1,"threshold"=>[54,E::ROWS.fetch(i)+1]})
    event=QA.start_interpreter(i+1)
    limit=System.uptime+4
    while event.running?
      event.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"a badge check teleported or stalled")
      Graphics.update if event.running?
    end
  end
  def self.closed(i)
    begin
      QA.path_to([54,E::ROWS.fetch(i)-1])
      raise "missing badge permitted passage"
    rescue RuntimeError=>e
      raise unless e.message.include?("Sem caminho")
    end
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"scratch save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    data=Module.new
    data.const_set(:REGISTRY,load_data("Data/blue-unova-route10-badges-registry.dat"))
    Object.const_set(:BlueRegionData,data)
    load File.expand_path("Data/blue-unova-route10-badges-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4055) && ![4040,4041,4045,4054,4074].any? { |n| infos.key?(n) },"wrong gate suite map")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4055,54,44]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    flags=state.fetch("field_events")
    flags["UNOVA"]=[]
    E::BADGES.each_with_index do |badge,i|
      touch(i)
      closed(i)
      QA.require!(flags["UNOVA"]==E::MARKS.first(i),"a badge check got ahead of the actual state")
      QA.step(2)
      QA.require!(BlueRegions.award(state,"UNOVA",badge),"couldn't award the isolated antecedent badge")
      if i==0
        state["current"]="KANTO"
        touch(0)
        closed(0)
        QA.require!(flags["UNOVA"].empty?,"badge check borrowed another region")
        QA.step(2)
        state["current"]="UNOVA"
      end
      touch(i)
      QA.require!(flags["UNOVA"]==E::MARKS.first(i+1),"local badge gate or its order stamp missing")
      QA.path_to([54,E::ROWS.fetch(i)-1]).each { |direction| QA.step(direction) }
    end
    QA.require!(QA.position==[4055,54,12],"badge path did not end at its final landing")
    QA.path_to([54,44]).each { |direction| QA.step(direction) }
    QA.require!(QA.position==[4055,54,44] && Dir.empty?(saves),"badge path could not be reversed normally")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n8:24:9|0|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaRoute10BadgeGatesQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaRoute10BadgeGatesQANoModal)
  PluginManager.runPlugins
  BlueUnovaRoute10BadgeGatesQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
