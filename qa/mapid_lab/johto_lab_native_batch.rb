# Johto Lab: compile the 42 projected rows, walk two seams, and load all staged maps.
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
    need(File.dirname(saves).downcase == profile.downcase,"scratch profile drift")
    Game.initialize
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    need(Settings::LANGUAGES.size <= 1,"native language selector not supported")
    Game.set_up_system
    mode=ENV.fetch("BLUE_MAPID_JOHTO_JR07_MODE")
    slot=SaveData.get_full_path("File A")
    need(File.dirname(File.expand_path(slot)).downcase==saves.downcase &&
         File.basename(slot)=="File A.rxdata","incorrect disposable save slot")
    if mode=="reload"
      stage(profile,"native cold reload")
      need(Dir.children(saves)==[File.basename(slot)] && !File.symlink?(slot),"unexpected cold slot state")
      data=SaveData.read_from_file(slot)
      SaveData.mark_values_as_unloaded
      Game.load(data)
      event=$game_map.events[912]
      need(position==[1000,31,46] && event && event.name=="JR07 fresh disk event" &&
           [event.x,event.y]==[31,45] && $game_self_switches[[1000,912,"A"]] &&
           !$game_self_switches[[83,912,"A"]] && $player.money==8071 &&
           $player.party.map(&:species)==[:TOTODILE] && $bag.quantity(:POTION)==3,
           "cold Johto native replay did not load exact disk identity and save state")
      File.binwrite(File.join(profile,"reload.txt"),[ENV.fetch("BLUE_MAPID_NONCE"),1000,31,46,912].join(","))
      return
    end
    need(mode=="seed" && Dir.empty?(saves),"initial test needs a fresh owned profile")
    stage(profile,"compile exact Johto seam")
    data="Data/map_connections.dat"
    legacy=load_data(data)
    sides={"North"=>"N","South"=>"S","East"=>"E","West"=>"W"}
    src="Data/blue-lab-jr06b-connections.txt"
    expected=File.readlines(src,chomp:true).map do |line|
      a,sa,x,b,sb,y=line.split(",",-1)
      [Integer(a),sides.fetch(sa),Integer(x),Integer(b),sides.fetch(sb),Integer(y)]
    end
    ids=(1000..1073).to_a
    need(expected.length==42 && expected.uniq==expected &&
          expected.all? { |r| ids.include?(r[0]) && ids.include?(r[3]) },"wrong Johto source graph")
    need(expected.include?([1001,"N",0,1000,"S",0]) &&
          expected.include?([1040,"N",3,1039,"S",0]),"source sample edges changed")
    need(legacy.is_a?(Array) && (legacy.flat_map { |r|r.values_at(0,3) } & ids).empty?,"legacy graphs overlap")
    Compiler.send(:compile_connections,src)
    read=load_data(data)
    need(read==expected,"compiled seam mismatch")
    save_data(legacy+read,data)
    MapFactoryHelper.clear
    stage(profile,"native Johto Route 34 to Goldenrod and back")
    pair([1001,31,0],[1000,31,46],8,2)
    stage(profile,"native Johto Route 38 to Route 39 and back")
    pair([1039,21,38],[1040,24,0],2,8)
    # Do not count these setup calls as player travel. Only the seams above are walked.
    infos=load_data("Data/MapInfos.rxdata")
    ids.each do |id|
      stage(profile,"native map setup #{id}")
      raw=load_data(sprintf("Data/Map%03d.rxdata",id))
      need(infos.key?(id) && raw.events.empty?,"unexpected staged event or missing index")
      $map_factory.setup(id)
      loaded=$game_map
      need(loaded.map_id==id && [loaded.width,loaded.height]==[raw.width,raw.height] &&
           loaded.events.empty?,"native map identity mismatch #{id}")
    end
    need(Dir.empty?(saves),"geometry proof produced save")
    stage(profile,"native Johto save after crossing R34 to Goldenrod")
    $scene.dispose if $scene.respond_to?(:dispose)
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[1001,31,0]
    Game.start_new
    need(position==[1001,31,0],"native save seed drift")
    $scene.createSpritesets
    Graphics.transition(0)
    cross([1001,31,0],[1000,31,46],8)
    $player.party.replace([Pokemon.new(:TOTODILE,10)])
    $player.money=8071
    need($bag.add(:POTION,3),"unexpected bag fixture")
    $game_self_switches[[1000,912,"A"]]=true
    need(Game.save("File A",safe:true) && File.file?(slot) && File.size(slot)>100,"native save failed")
    file="Data/Map1000.rxdata"
    disk=load_data(file)
    need(disk.events.empty? && disk.width>31 && disk.height>46,"bad disk witness target")
    native=RPG::Event.new(31,45)
    native.id=912
    native.name="JR07 fresh disk event"
    disk.events[912]=native
    save_data(disk,file)
    File.binwrite(File.join(profile,"terrain.txt"),
      [ENV.fetch("BLUE_MAPID_NONCE"),42,ids.size,1001,1000,1001,1039,1040,1039].join(","))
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
