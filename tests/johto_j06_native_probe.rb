# Bounded native Route30 evidence on an exact disposable mounted profile.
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
  def self.pos; position[1,2]; end
  def self.audit(src, dst)
    need(position == src && !$DEBUG && !$game_player.through && !$PokemonGlobal.surfing,
         "unexpected scratch movement state")
    cross(src,dst,8)
    m = $game_map
    need(m.map_id == 1027 && m.events.empty? && !$PokemonGlobal.surfing,"Route30 overlay or Surf present")
    goals = @north.map { |row| row[0][1,2] }
    outcome = BlueJohtoJ06WalkGraph.trace(m.width,m.height,pos,goals) do |xy,d|
      m.passable?(*xy,d,$game_player)
    end
    walked = false
    if outcome[:goal] && outcome[:path].length <= 240
      before = []
      outcome[:path].each do |d, dest|
        before << [BlueJohtoJ06WalkGraph::DIR.fetch(d)[2],position]
        cross(position,[1027,*dest],d)
      end
      edge = @north.find { |row| row[0][1,2] == outcome[:goal] }
      cross(*edge,8)
      cross(edge[1],edge[0],2)
      before.reverse_each { |d, p| cross(position,p,d) }
      walked = true
    end
    need(position == dst && !$PokemonGlobal.surfing && !$game_player.through,
         "Route30 returned to wrong position")
    cross(dst,src,2)
    [outcome[:visited], outcome[:path].length, outcome[:goal] ? 1 : 0, walked ? 1 : 0]
  end

  def self.run
    profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(File.dirname(saves).downcase == profile.downcase && Dir.empty?(saves),"scratch profile required")
    Game.initialize
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    need(Settings::LANGUAGES.size <= 1,"native language selector not supported")
    Game.set_up_system
    File.binwrite(File.join(profile,"stage.txt"),"compile source seams")
    data="Data/map_connections.dat"
    legacy=load_data(data)
    source="Data/blue-lab-jr06b-connections.txt"
    ids=(1000..1073).to_a
    need(legacy.is_a?(Array) && (legacy.flat_map { |r|r.values_at(0,3) } & ids).empty?,"legacy graphs overlap")
    Compiler.send(:compile_connections,source)
    fresh=load_data(data)
    need(fresh.is_a?(Array) && fresh.length==42 &&
         fresh.any? { |r| r.values_at(0,3).sort == [1003,1027] } &&
         fresh.any? { |r| r.values_at(0,3).sort == [1027,1028] },"projected graph mismatch")
    save_data(legacy+fresh,data)
    rows = File.readlines(File.join(profile,"edges.txt"),chomp:true).map do |line|
      line.split(",").map { |n| Integer(n,10) }
    end
    need(rows.size == 7 && rows.all? { |r| r.size==6 && r.all? { |n| n>=0 } },"unexpected source seam proof")
    south = rows.take(2).map { |r| [r[0,3],r[3,3]] }
    @north=rows.drop(2).map { |r| [r[0,3],r[3,3]] }
    need(south.all? { |a,b| [a[0], b[0]] == [1003,1027] } &&
         @north.all? { |a,b| [a[0], b[0]] == [1027,1028] },"unexpected physical owners")
    proof = south.map.with_index do |(src,dst),i|
      File.binwrite(File.join(profile,"stage.txt"),"native south ingress #{i}")
      $scene.dispose if $scene.respond_to?(:dispose)
      $data_system.start_map_id,$data_system.start_x,$data_system.start_y = src
      Game.start_new
      $scene.createSpritesets
      Graphics.transition(0)
      audit(src,dst)
    end
    need(Dir.empty?(saves),"native walk produced save")
    File.binwrite(File.join(profile,"r30-native.txt"),
                  ([ENV.fetch("BLUE_MAPID_NONCE")]+proof.flatten).join(","))
  end
end

