# Closed, disposable Route 3 V1 <-> Wellspring 1F engine witness.
module BlueUnovaApprovedR3CaveQA
  QA=BlueMapIDComposedQA
  OUT={"source"=>4048,"event"=>1,"threshold"=>[5,8],"destination"=>4076,"arrival"=>[29,6]}.freeze
  BACK={"source"=>4076,"event"=>1,"threshold"=>[30,6],"destination"=>4048,"arrival"=>[6,8]}.freeze

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"not a new scratch profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4048,4076].all? { |n| infos.key?(n) } &&
      ![4035,4040,4066,4002].any? { |n| infos.key?(n) },"unexpected external or reserved map")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4048,6,8]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(QA.position==[4048,6,8] && $game_map.events.size==3,"wrong approved Route 3 fixture")
    QA.require!([[7,47],[82,29]].all? { |x,y| [2,4,6,8].none? { |d| $game_map.passableStrict?(x,y,d) } },
      "Nacrene or Striaton threshold is not closed")
    native_sets=scene.instance_variable_get(:@spritesets)
    ss=native_sets.values.find { |entry| entry.instance_variable_get(:@unova_route3_qa_chunks) }
    pages=ss && ss.instance_variable_get(:@unova_route3_qa_chunks)
    QA.require!(pages && pages.length==24 && pages.all? { |sprite,_,_| !sprite.disposed? && sprite.bitmap },
      "approved Route 3 raster pages are missing")
    forward=QA.cross(scene,OUT)
    QA.require!(QA.position==[4076,29,6] && $game_map.events.size==1,"wrong cave arrival or story leaked")
    walk=QA.path_to([24,11])
    QA.require!(walk.length>=6,"dry-ground traversal did not move through the cave")
    walk.each { |d| QA.step(d) }
    QA.require!(!$game_map.events.values.any?(&:starting),"unexpected cave actor or shortcut")
    scene.dispose
    scene=nil
    save=QA.reload_here
    QA.require!(save==[4076,24,11] && $game_map.events.size==1,"reopen changed cave position or access")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    back=QA.cross(scene,BACK)
    QA.require!(QA.position==[4048,6,8] && !$game_map.events.values.any?(&:starting),
      "cave return changed Route 3 arrival")
    QA.require!(Dir.children(saves).any? { |s| s.start_with?("File A.") },"missing disposable slot")
    lines=[ENV.fetch("BLUE_MAPID_NONCE"),"UNOVA_APPROVED_R3_WELLSPRING_DRY_ROUNDTRIP_REOPEN_OK",
      [forward["from"],*forward["to"],forward["steps"]].join(","),
      [back["from"],*back["to"],back["steps"]].join(","),save.join(","),walk.length.to_s]
    File.binwrite(File.join(profile,"proof.txt"),lines.join("\n"))
  ensure
    scene.dispose if scene
  end
end
begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaApprovedR3NoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaApprovedR3NoModal)
  PluginManager.runPlugins
  Spriteset_Map.prepend(UnovaApprovedRoute3RasterQA)
  BlueUnovaApprovedR3CaveQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
