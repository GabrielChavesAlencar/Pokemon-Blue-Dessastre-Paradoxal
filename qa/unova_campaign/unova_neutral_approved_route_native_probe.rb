# Route-only visual/collision QA. No route events, encounters or real saves.
module BlueUnovaNeutralRouteQA
  QA=BlueMapIDComposedQA
  ID, GRID, SPAWN, TARGETS, PAGE_COUNT=BLUE_UNOVA_NEUTRAL_ROUTE
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"Not a fresh scratch profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(ID) && !infos.key?(4040),"Wrong independent route index")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[ID,*SPAWN]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(QA.position==[ID,*SPAWN] && [$game_map.width,$game_map.height]==GRID &&
      $game_map.events.empty? && $game_map.tileset_name=="UnovaApprovedGeometry#{ID}","Wrong route or unexpected event")
    ss=scene.instance_variable_get(:@spritesets).values.find { |s| s.instance_variable_get(:@unova_qa_chunks) }
    pages=ss && ss.instance_variable_get(:@unova_qa_chunks)
    QA.require!(pages && pages.length==PAGE_COUNT && pages.all? { |s,_,_| !s.disposed? && s.bitmap },
      "Approved route graphics failed to render")
    w,h=GRID
    border=(0...w).flat_map { |x| [[x,0],[x,h-1]] }+(1...(h-1)).flat_map { |y| [[0,y],[w-1,y]] }
    QA.require!(border.none? { |x,y| [2,4,6,8].any? { |d| $game_map.passableStrict?(x,y,d) } },
      "Route border unexpectedly opened")
    walked=[]
    TARGETS.each do |p|
      path=QA.path_to(p)
      QA.require!(!path.empty?,"No physical traversal to waypoint")
      path.each { |d| QA.step(d) }
      QA.require!(QA.position==[ID,*p],"Physical walk missed its target")
      walked<<[p,path.size]
    end
    scene.dispose
    scene=nil
    save=QA.reload_here
    QA.require!(save==[ID,*TARGETS.last] && $game_map.events.empty? &&
      Dir.children(saves).any? { |f| f.start_with?("File A.") },"Save reopen did not preserve geometry")
    lines=[ENV.fetch("BLUE_MAPID_NONCE"),"UNOVA_NEUTRAL_APPROVED_ROUTE_NATIVE_OK",save.join(",")]
    walked.each { |p,len| lines<<[*p,len].join(",") }
    File.binwrite(File.join(profile,"proof.txt"),lines.join("\n"))
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaNeutralRouteNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaNeutralRouteNoModal)
  PluginManager.runPlugins
  Spriteset_Map.prepend(Object.const_get("UnovaGeometry#{BlueUnovaNeutralRouteQA::ID}RasterQA"))
  BlueUnovaNeutralRouteQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
