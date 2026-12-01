# Stock Windows consumer for the two source-authentic geometry pairs.
module BlueMapIDComposedQA
  def self.need(ok,text); raise text unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.cross(from,to,d)
    original = $map_factory
    need(position == from && !pbMapInterpreter.running? && !$game_temp.player_transferring,"seam start")
    need($game_player.passable?(from[1],from[2],d),"stock geometry edge blocked #{from}")
    $game_player.move_generic(d,true)
    t = System.uptime + 4
    while $game_player.moving?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < t,"animation timeout")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(position == to && $map_factory.equal?(original) && !pbMapInterpreter.running? &&
      !$game_temp.player_transferring,"native joined geography expected #{to}, saw #{position}")
  end
  def self.pair(a,b,d,back)
    if $scene.respond_to?(:dispose)
      $scene.dispose
    end
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y = a
    Game.start_new
    need(position == a && !$game_player.through && !$DEBUG,"geometry QA start drift")
    $scene.createSpritesets
    Graphics.transition(0)
    cross(a,b,d)
    cross(b,a,back)
  end
  def self.stage(profile,text)
    File.binwrite(File.join(profile,"stage.txt"),text)
  end
  def self.run
    profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(File.dirname(saves).downcase == profile.downcase && Dir.empty?(saves),"scratch profile drift")
    Game.initialize
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    need(Settings::LANGUAGES.size <= 1,"native language selector not supported")
    Game.set_up_system
    stage(profile,"compile both source seams")
    data="Data/map_connections.dat"
    legacy=load_data(data)
    expected=[[276,"E",0,277,"W",0],[1001,"N",0,1000,"S",0],[2000,"N",0,2001,"S",0],[3000,"N",2,3001,"S",0]]
    ids=[276,277,278,1000,1001,2000,2001,3000,3001]
    need(legacy.is_a?(Array) && (legacy.flat_map { |r|r.values_at(0,3) } & ids).empty?,"legacy graphs overlap")
    Compiler.send(:compile_connections,"Data/blue-lab-w05-connections.txt")
    read=load_data(data)
    need(read==expected,"compiled seam mismatch")
    save_data(legacy+read,data)
    MapFactoryHelper.clear
    stage(profile,"native Kanto original Route9 and Route10")
    pair([276,71,19],[277,0,19],6,4)
    stage(profile,"native Johto original Route34 and Goldenrod")
    pair([1001,31,0],[1000,31,46],8,2)
    stage(profile,"native Hoenn original Littleroot and Route101")
    pair([2000,10,0],[2001,10,19],8,2)
    stage(profile,"native Sinnoh original Twinleaf and Route201")
    pair([3000,18,0],[3001,16,29],8,2)
    need(Dir.empty?(saves),"geometry proof produced save")
    File.binwrite(File.join(profile,"terrain.txt"),
      [ENV.fetch("BLUE_MAPID_NONCE"),276,277,276,1001,1000,1001,2000,2001,2000,3000,3001,3000,8].join(","))
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueMapIDNativeNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueMapIDNativeNoModal)
  PluginManager.runPlugins
  BlueMapIDComposedQA.run
rescue Exception => e
  note=([e.class.to_s,e.message]+Array(e.backtrace).first(8)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),note)
  warn note
  exit! 1
end
exit
