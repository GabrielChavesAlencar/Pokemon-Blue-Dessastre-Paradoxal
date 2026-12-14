# Camera and native bitmap proof only; the player never enters the artwork.
module BlueUnovaSealedArtQA
  QA=BlueMapIDComposedQA
  ID, GRID, SPAWN, PAGE_COUNT, SAMPLES, BLOCKED=BLUE_UNOVA_SEALED_ART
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
    QA.require!(BLOCKED.all? { |x,y| [2,4,6,8].none? { |dir| $game_map.passableStrict?(x,y,dir) } },
      "Art-only floor or gate unexpectedly walkable")
    counts=SAMPLES.map do |panel|
      panel.each do |index,x,y,r,g,b,a|
        sprite,px,py=pages.fetch(index)
        pos_x=px+x
        pos_y=py+y
        $game_map.instance_variable_set(:@display_x,[pos_x-32,0].max*Game_Map::X_SUBPIXELS)
        $game_map.instance_variable_set(:@display_y,[pos_y-32,0].max*Game_Map::Y_SUBPIXELS)
        ss.send(:unova_qa_move_chunks)
        QA.require!(sprite.visible && (0...Graphics.width).include?(sprite.x+x) &&
          (0...Graphics.height).include?(sprite.y+y),"Art sample outside camera")
        color=sprite.bitmap.get_pixel(x,y)
        QA.require!([color.red,color.green,color.blue,color.alpha].map { |c| c.round }==[r,g,b,a],
          "Native bitmap differs from approved art")
      end
      Graphics.update
      panel.length
    end
    QA.require!(QA.position==[ID,*SPAWN] && Dir.empty?(saves),"Camera-only probe moved player or wrote a save")
    lines=[ENV.fetch("BLUE_MAPID_NONCE"),"UNOVA_SEALED_ART_NATIVE_OK","visual,1",*counts.map(&:to_s)]
    File.binwrite(File.join(profile,"proof.txt"),lines.join("\n"))
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaSealedArtNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaSealedArtNoModal)
  PluginManager.runPlugins
  Spriteset_Map.prepend(Object.const_get("UnovaGeometry#{BlueUnovaSealedArtQA::ID}RasterQA"))
  BlueUnovaSealedArtQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
