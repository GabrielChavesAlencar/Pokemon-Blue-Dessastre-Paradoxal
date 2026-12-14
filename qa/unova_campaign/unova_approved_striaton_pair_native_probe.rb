# Disposable approved Striaton geometry, puzzle and reciprocal doorway.
module BlueUnovaApprovedStriatonQA
  QA = BlueMapIDComposedQA
  OUT = {"source"=>4066,"event"=>1,"threshold"=>[54,10],"destination"=>4067,"arrival"=>[8,30]}.freeze
  BACK = {"source"=>4067,"event"=>10,"threshold"=>[8,31],"destination"=>4066,"arrival"=>[54,11]}.freeze

  def self.pages(scene, map, count)
    sets=scene.instance_variable_get(:@spritesets)
    ivar=:"@unova_qa_chunks#{map}"
    ss=sets.values.find { |entry| entry.instance_variable_get(ivar) }
    list=ss && ss.instance_variable_get(ivar)
    QA.require!(list && list.size==count && list.all? { |sprite,_,_| !sprite.disposed? && sprite.bitmap },
                "Missing approved artwork for #{map}")
  end

  def self.touch(room, element)
    id=1+room*3+element
    ev=$game_map.events.fetch(id)
    QA.path_to([ev.x,ev.y]).each { |d| QA.step(d) }
    QA.require!(ev.starting && ev.trigger==1,"Plate #{id} did not start on touch")
    QA.finish_interaction(id)
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"Not a new scratch profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==209 && [4066,4067].all? { |id| infos.key?(id) } &&
      ![4002,4040,4047,4048].any? { |id| infos.key?(id) },"External or reserved map mounted")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4066,47,12]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    QA.require!(QA.position==[4066,47,12] && $game_map.events.size==1,"Wrong plaza fixture")
    pages(scene,4066,10)
    forward=QA.cross(scene,OUT)
    QA.require!(QA.position==[4067,8,30] && $game_map.events.size==10,"Wrong gym fixture")
    pages(scene,4067,4)
    mod=UnovaApprovedStriatonPanelsQA
    state=:@unova_approved_panels_qa
    QA.require!(mod::BAND.all? { |band| band.all? { |y| $game_map.data[9,y,0]==384 } },"Curtain already open")
    touch(0,0)
    QA.require!($game_map.instance_variable_get(state).nil? && $game_map.data[9,23,0]==384,
                "Wrong plate opened a curtain")
    mod::ANSWERS.each_with_index do |element, room|
      touch(room,element)
      QA.require!($game_map.instance_variable_get(state)==room+1 &&
        mod::BAND.each_with_index.all? { |band,i| band.all? { |y| $game_map.data[9,y,0]==(i<=room ? 385 : 384) } },
        "Incorrect curtain progression in room #{room+1}")
    end
    QA.path_to([9,6]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4067,9,6],"Could not walk to the empty leader area")
    back=QA.cross(scene,BACK)
    QA.require!(QA.position==[4066,54,11] && $game_map.events.size==1,"Unexpected return from gym")
    scene.dispose
    scene=nil
    save=QA.reload_here
    QA.require!(save==[4066,54,11] && Dir.children(saves).any? { |s| s.start_with?("File A.") },
      "Plaza position did not survive a disposable reopen")
    lines=[ENV.fetch("BLUE_MAPID_NONCE"),"UNOVA_STRIATON_APPROVED_PAIR_NATIVE_PANELS_OK",
      [forward["from"],*forward["to"],forward["steps"]].join(","),
      [back["from"],*back["to"],back["steps"]].join(","),save.join(","),"3"]
    File.binwrite(File.join(profile,"proof.txt"),lines.join("\n"))
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaApprovedStriatonNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaApprovedStriatonNoModal)
  PluginManager.runPlugins
  Spriteset_Map.prepend(UnovaGeometry4066RasterQA)
  Spriteset_Map.prepend(UnovaGeometry4067RasterQA)
  BlueUnovaApprovedStriatonQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
