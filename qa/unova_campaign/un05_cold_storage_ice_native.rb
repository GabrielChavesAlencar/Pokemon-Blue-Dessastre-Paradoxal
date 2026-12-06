module BlueUnovaColdStorageIceQA
  QA=BlueMapIDComposedQA
  TRIPS=[
    [[9,24],8,[9,8],16], [[9,8],6,[24,8],15],
    [[24,8],4,[9,8],15], [[9,8],2,[9,24],16]
  ].freeze

  def self.slide(scene,trip)
    a,d,b,steps=trip
    QA.require!(QA.position==[4015,*a] && !$game_player.pbTerrainTag.ice &&
      !$PokemonGlobal.ice_sliding,"tried starting a slide on the wrong tile")
    $game_player.move_generic(d,true) # The only commanded direction per lane.
    deadline=System.uptime+20
    moving=false
    positions=[]
    loop do
      Graphics.update
      Input.update
      scene.update
      point=[$game_player.x,$game_player.y]
      positions << point if positions.last!=point
      moving||=$PokemonGlobal.ice_sliding
      break if point==b && !$game_player.moving? && !$PokemonGlobal.ice_sliding
      QA.require!($game_map.map_id==4015 && (a[0]==b[0] ? point[0]==a[0] : point[1]==a[1]) &&
        System.uptime<deadline,"native slide didn't stop at the intended bank: #{trip.inspect} got #{point.inspect}")
    end
    QA.require!(moving && positions.length==steps && !$game_player.pbTerrainTag.ice &&
      $game_player.walk_anime,"slide did not use native automatic movement or restore animation")
    positions.length
  end

  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==208 && infos.key?(4015) && ![4019,4021,4040,4050].any? { |n| infos.key?(n) },
      "expected only a temporary Cold Storage")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4015,17,27]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    dry=QA.path_to([9,24])
    QA.require!(dry.all? { |d| [2,4,6,8].include?(d) } && GameData::TerrainTag.get(12).ice,
      "wrong path or game ice id")
    dry.each { |d| QA.step(d) }
    out=[slide(scene,TRIPS[0]),slide(scene,TRIPS[1])]
    QA.path_to([24,4]).each { |d| QA.step(d) }
    QA.require!(QA.position==[4015,24,4] && $game_map.events.empty?,"container marker isn't inert")
    QA.path_to([24,8]).each { |d| QA.step(d) }
    back=[slide(scene,TRIPS[2]),slide(scene,TRIPS[3])]
    QA.path_to([17,27]).each { |d| QA.step(d) }
    QA.require!([out,back]==[[16,15],[15,16]] && QA.position==[4015,17,27] && Dir.empty?(saves),
      "one of four ice paths failed, or profile unexpectedly saved")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n16:15:15:16")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaColdStorageIceNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaColdStorageIceNoModal)
  PluginManager.runPlugins
  BlueUnovaColdStorageIceQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
