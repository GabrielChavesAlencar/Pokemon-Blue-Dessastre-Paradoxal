# Approved Nacrene Museum artwork with historical exterior, isolated from the story.
module BlueUnovaApprovedMuseumQA
  QA=BlueMapIDComposedQA
  IN={"source"=>4035,"event"=>1,"threshold"=>[20,8],"destination"=>4037,"arrival"=>[8,19]}.freeze
  OUT={"source"=>4037,"event"=>1,"threshold"=>[8,20],"destination"=>4035,"arrival"=>[20,9]}.freeze

  def self.check_museum
    QA.require!($game_map.map_id==4037 && $game_map.width==18 && $game_map.height==21 &&
      $game_map.tileset_name=="UnovaNacreneMuseumApproved4037" && $game_map.events.size==1,
      "Wrong approved museum map or tileset")
    QA.require!([2,4,6,8].none? { |d| $game_map.passableStrict?(8,1,d) },
      "Museum library threshold has become passable")
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"Not a fresh scratch profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4035,4037].all? { |i| infos.key?(i) } &&
      ![4036,4040,4048].any? { |i| infos.key?(i) },"Library, Castle or Route 3 mounted")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4035,20,9]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(QA.position==[4035,20,9] && $game_map.events.size==1,"Historical exterior fixture changed")
    f=QA.cross(scene,IN)
    check_museum
    [[5,10],[12,10],[8,3]].each do |spot|
      QA.path_to(spot).each { |d| QA.step(d) }
      QA.require!(QA.position==[4037,*spot],"Museum corridor did not reach the authored target")
    end
    scene.dispose
    scene=nil
    save=QA.reload_here
    QA.require!(save==[4037,8,3],"Reopen lost museum position")
    check_museum
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    back=QA.cross(scene,OUT)
    QA.require!(QA.position==[4035,20,9] && Dir.children(saves).any? { |s| s.start_with?("File A.") },
      "Museum return failed or scratch save is missing")
    lines=[ENV.fetch("BLUE_MAPID_NONCE"),"UNOVA_NACRENE_MUSEUM_APPROVED_NATIVE_OK",
      [f["from"],*f["to"],f["steps"]].join(","),
      [back["from"],*back["to"],back["steps"]].join(","),save.join(",")]
    File.binwrite(File.join(profile,"proof.txt"),lines.join("\n"))
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaApprovedMuseumNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaApprovedMuseumNoModal)
  PluginManager.runPlugins
  BlueUnovaApprovedMuseumQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
