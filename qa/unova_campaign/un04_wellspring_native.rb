module BlueUnovaWellspringQA
  QA=BlueMapIDComposedQA
  FORWARD={"source"=>4048,"event"=>1,"threshold"=>[12,0],"destination"=>4076,"arrival"=>[13,22]}.freeze
  RETURN={"source"=>4076,"event"=>1,"threshold"=>[13,23],"destination"=>4048,"arrival"=>[12,1]}.freeze

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4048,4076].all? { |n| infos.key?(n) } &&
      ![4035,4040,4066,4002].any? { |n| infos.key?(n) },"wrong scratch map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4048,12,1]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(QA.position==[4048,12,1] &&
      [2,4,6,8].none? { |d| $game_map.passableStrict?(0,17,d) },"unexpected start or Nacrene exit open")
    out=QA.cross(scene,FORWARD)
    QA.require!(QA.position==[4076,13,22] && !$game_map.events.values.any?(&:starting) &&
      $game_map.events.size==1,"unsafe cave arrival or unproved event present")
    there=QA.path_to([22,8])
    there.each { |d| QA.step(d) }
    QA.require!(QA.position==[4076,22,8] && !$game_map.events.values.any?(&:starting),"event marker not inert")
    retreat=QA.path_to([13,22])
    retreat.each { |d| QA.step(d) }
    back=QA.cross(scene,RETURN)
    QA.require!(QA.position==[4048,12,1] && !$game_map.events.values.any?(&:starting) &&
      Dir.empty?(saves),"unsafe return or unexpected scratch save")
    QA.require!([out["steps"],there.length,retreat.length,back["steps"]]==[1,23,23,1],"wrong Wellspring movement")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2:1:23:23:1:closed-west")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaWellspringNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaWellspringNoModal)
  PluginManager.runPlugins
  BlueUnovaWellspringQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
