# W04 native consumer. Only authentic fixture RXDATA and one compiled PBS
# edge; no injected map transfer or changed production script.
module BlueMapIDProjectionNative
  IDS = [276,1000,2000,3000,4000,5000,9000].freeze
  def self.need(ok, text); raise text unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.stage(s); File.binwrite(File.join(@profile,"stage.txt"),s); end
  def self.cross(from,to,d)
    factory = $map_factory
    need(position == from && !pbMapInterpreter.running? && !$game_temp.player_transferring, "seam start")
    need($game_player.passable?(from[1],from[2],d), "seam blocked")
    $game_player.move_generic(d,true)
    t = System.uptime + 4
    while $game_player.moving?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < t, "seam animation")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(position == to && $map_factory.equal?(factory) && !pbMapInterpreter.running? &&
         !$game_temp.player_transferring, "projected seamless arrival")
  end
  def self.run
    @profile = File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    stage("initialize native")
    Game.initialize
    saves = File.realpath(File.join(@profile,"saves"))
    need(File.dirname(saves).downcase == @profile.downcase && Dir.empty?(saves), "nonisolated save path")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    need(Settings::LANGUAGES.size <= 1,"unexpected language selector")
    Game.set_up_system
    stage("mount projected index and maps")
    old = load_data("Data/MapInfos.rxdata")
    refs = load_data("BlueProjection/Data/MapInfos.rxdata")
    need(refs.keys == IDS && (old.keys & IDS).empty?, "occupied target")
    need(refs[276].parent_id == 0 && IDS.drop(1).all? { |n| refs[n].parent_id == 276 }, "projected parents")
    floor = 384
    tileset = load_data("Data/Tilesets.rxdata").fetch(27)
    need((tileset.passages[floor] & 15) == 0 && tileset.priorities[floor] == 0 && tileset.terrain_tags[floor] == 0,"fixture floor")
    IDS.each do |n|
      f = format("Map%03d.rxdata",n)
      need(!File.exist?("Data/#{f}"),"map path collision")
      map = load_data("BlueProjection/Data/#{f}")
      need([map.width,map.height] == [16,12],"wrong projected terrain")
      map.tileset_id = 27
      map.height.times { |y| map.width.times { |x| map.data[x,y,0] = floor } }
      save_data(map,"Data/#{f}")
    end
    need(load_data("Data/Map1000.rxdata").events.fetch(2).pages.first.list.first.parameters ==
          [0,276,11,6,4,0],"native Ruby did not read projected command 201")
    save_data(old.merge(refs),"Data/MapInfos.rxdata")
    metadata = "Data/map_connections.dat"
    edges = load_data(metadata)
    need((edges.flat_map { |r| r.values_at(0,3) } & IDS).empty?,"legacy edge collision")
    stage("native PBS compile")
    Compiler.send(:compile_connections,"BlueProjection/connections.txt")
    new_edges = load_data(metadata)
    need(new_edges == [[276,"E",0,1000,"W",0]],"compiler did not read projected PBS")
    save_data(edges+new_edges,metadata)
    MapFactoryHelper.clear
    need(MapFactoryHelper.mapsConnected?(276,1000) && MapFactoryHelper.mapsConnected?(1000,276),"projected factory seam")
    $data_system.start_map_id, $data_system.start_x, $data_system.start_y = [276,15,8]
    Game.start_new
    $scene.createSpritesets
    Graphics.transition(0)
    stage("actual projected crossing")
    cross([276,15,8],[1000,0,8],6)
    cross([1000,0,8],[276,15,8],4)
    need(Dir.empty?(saves),"unexpected save during projection proof")
    result = [ENV.fetch("BLUE_MAPID_NONCE"),276,1000,276,2].join(",")
    File.binwrite(File.join(@profile,"projection-receipt.txt"),result)
  end
end

begin
  $DEBUG = false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueProjectionNoModal
    def error(message); raise RuntimeError, message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueProjectionNoModal)
  PluginManager.runPlugins
  BlueMapIDProjectionNative.run
rescue Exception => error
  detail = ([error.class.to_s,error.message]+Array(error.backtrace).first(8)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),detail)
  warn detail
  exit! 1
end
exit
