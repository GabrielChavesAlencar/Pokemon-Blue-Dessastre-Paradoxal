module BlueUnovaNacreneMuseumQA
  QA=BlueMapIDComposedQA
  TRAVEL=[
    {"source"=>4035,"event"=>1,"threshold"=>[20,8],"destination"=>4037,"arrival"=>[15,20]},
    {"source"=>4037,"event"=>2,"threshold"=>[15,0],"destination"=>4036,"arrival"=>[15,26]},
    {"source"=>4036,"event"=>1,"threshold"=>[15,27],"destination"=>4037,"arrival"=>[15,1]},
    {"source"=>4037,"event"=>1,"threshold"=>[15,21],"destination"=>4035,"arrival"=>[20,9]}
  ].freeze
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==210 && [4035,4036,4037].all? { |n| infos.key?(n) } &&
      ![4002,4040,4044,4048,4076].any? { |n| infos.key?(n) },"wrong isolated map index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4035,40,17]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!([[0,17],[41,17]].all? { |pt| [2,4,6,8].none? { |d| $game_map.passableStrict?(*pt,d) } },
                "Nacrene exits active before the story gate")
    reports=[]
    reports << QA.cross(scene,TRAVEL[0])
    QA.require!($game_map.events.size==2,"wrong museum staging")
    reports << QA.cross(scene,TRAVEL[1])
    QA.require!($game_map.events.size==1,"puzzle or trainer loaded too early")
    path=QA.path_to([15,6])
    path.each { |d| QA.step(d) }
    QA.require!(QA.position==[4036,15,6],"Lenora marker is not accessible in the draft fixture")
    retreat=QA.path_to([15,26])
    retreat.each { |d| QA.step(d) }
    reports << QA.cross(scene,TRAVEL[2])
    reports << QA.cross(scene,TRAVEL[3])
    QA.require!(reports.map { |r| r["steps"] } == [29,20,1,20] &&
      path.length==20 && retreat.length==20 && QA.position==[4035,20,9] &&
      !$game_map.events.values.any?(&:starting) && Dir.empty?(saves),"wrong Nacrene route or return")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n4:20:20:closed-east-west")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNacreneMuseumNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNacreneMuseumNoModal)
  PluginManager.runPlugins
  BlueUnovaNacreneMuseumQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
