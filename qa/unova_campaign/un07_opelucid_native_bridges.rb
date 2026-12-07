module BlueUnovaOpelucidBridge
  MID=4042
  MARKS=%w[OPELUCID_EAST_BRIDGE OPELUCID_NORTH_BRIDGE OPELUCID_UPPER_EAST_BRIDGE].freeze
  PLATES=[[12,29],[22,26],[26,16]].freeze
  GAPS=[[[14,29],[15,29],[16,29]],[[22,22],[22,23],[22,24]],[[28,16],[29,16],[30,16]]].freeze
  def self.press(index)
    return false if $DEBUG || !$game_map || $game_map.map_id!=MID || !$game_player ||
      [$game_player.x,$game_player.y]!=PLATES.fetch(index)
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
    ev=state.fetch("field_events")
    marks=ev.fetch("UNOVA",[])
    return false unless MARKS.first(index).all? { |old| marks.include?(old) } && !marks.include?(MARKS.fetch(index))
    ev["UNOVA"]=marks+[MARKS.fetch(index)]
    $game_map.unova_qa_move_dragon_bridge(index)
    true
  end
  module Geometry
    def unova_qa_move_dragon_bridge(index)
      return unless map_id==BlueUnovaOpelucidBridge::MID
      BlueUnovaOpelucidBridge::GAPS.fetch(index).each { |x,y| @map.data[x,y,1]=0 }
    end
  end
end
Game_Map.prepend(BlueUnovaOpelucidBridge::Geometry)

module BlueUnovaOpelucidBridgeQA
  QA=BlueMapIDComposedQA
  E=BlueUnovaOpelucidBridge
  TARGETS=[[18,29],[22,20],[32,16]].freeze
  def self.trigger(i)
    entry={"source"=>4042,"event"=>i+1,"threshold"=>E::PLATES.fetch(i)}
    QA.start_door(entry)
    e=QA.start_interpreter(i+1)
    limit=System.uptime+4
    while e.running?
      e.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"switch forced a teleport or stalled")
      Graphics.update if e.running?
    end
  end
  def self.unreachable(target)
    begin
      QA.path_to(target)
      raise "a closed bridge can be walked around"
    rescue RuntimeError=>e
      raise unless e.message.include?("Sem caminho")
    end
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"scratch save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-opelucid-bridge-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-opelucid-bridge-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4042) && ![4040,4041,4045,4054,4055,4074].any? { |id| infos.key?(id) },
       "Opelucid bridge suite mounted unrelated maps")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4042,8,33]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    QA.require!(BlueRegions.award(state,"UNOVA","FREEZE"),"Freeze antecedent unavailable")
    flags=state.fetch("field_events")
    flags["UNOVA"]=[]
    unreachable(TARGETS.first)
    state["current"]="KANTO"
    trigger(0)
    QA.require!(flags["UNOVA"].empty?,"switch borrowed progression from another region")
    unreachable(TARGETS.first)
    QA.step(4)
    state["current"]="UNOVA"
    visited=[]
    TARGETS.each_with_index do |target,i|
      unreachable(target)
      trigger(i)
      QA.require!(flags["UNOVA"]==E::MARKS.first(i+1),"switch did not open only its intended gap")
      QA.path_to(target).each { |step| QA.step(step); visited<<QA.position.drop(1) }
    end
    QA.require!((E::GAPS.flatten(1)-visited).empty? && QA.position==[4042,32,16] &&
      !BlueRegions.local_achievements(state,"UNOVA").include?("LEGEND"),"a bridge was bypassed or gave a badge")
    QA.path_to([8,33]).each { |step| QA.step(step) }
    QA.require!(QA.position==[4042,8,33] && flags["UNOVA"]==E::MARKS && Dir.empty?(saves),"switches could not be retraced")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n3:9:1|0|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaOpelucidBridgeQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaOpelucidBridgeQANoModal)
  PluginManager.runPlugins
  BlueUnovaOpelucidBridgeQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
