# Isolated Galar Game.exe probe; no story, warps, or saves.
module BlueMapIDGalarPostwickRoute1Seam
  MARKER = "MAPID_GALAR_B01C_POSTWICK_ROUTE1_NATIVE_TWO_WAY_OK".freeze
  IDS = [7000,7011].freeze
  CONNECTION = [7000,"N",25,7011,"S",14].freeze
  GRAPH = "Data/map_connections.dat".freeze
  SOURCE = "Data/blue-galar-postwick-route1-qa.txt".freeze
  DELTA = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  TO_ROUTE_NORTH = "88888686868888884448888886868886".freeze
  TO_ROUTE_SOUTH = "22224242422222262662222242224224".freeze
  TO_POSTWICK_FOREST = "22222262662222222244444444444444442444244444444".freeze

  def self.need(condition,message)
    raise message unless condition
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.trace(msg)
    puts msg
    File.binwrite(File.join(@profile,"stage.txt"),msg+"\n")
  end

  def self.idle?
    !$DEBUG && !$game_player.through && !pbMapInterpreter.running? && !$game_temp.player_transferring &&
      $map_factory.equal?(@factory)
  end

  def self.drive(d,target = nil,blocked = false)
    before = pos
    dx,dy = DELTA.fetch(d)
    local_target = [before[0],before[1]+dx,before[2]+dy]
    native_bounds = $game_map.valid?(*local_target.values_at(1,2))
    target ||= local_target
    expected_crossing = target[0] != before[0]
    need(idle? && native_bounds != expected_crossing,
         "wrong source geometry before #{before.inspect}/#{d}")
    need($game_player.passable?(before[1],before[2],d) == !blocked,
         "wrong permission or collision #{before.inspect}/#{d}")
    $game_player.move_generic(d,true)
    deadline = System.uptime + 4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline,"native step timed out")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    want = blocked ? before : target
    need(pos == want && idle?,"native position #{pos.inspect}, expected #{want.inspect}")
    if blocked
      @blocks += 1
    else
      @moves += 1
      @crosses += 1 if expected_crossing
    end
  end

  def self.walk(seq,endpoint)
    seq.each_char { |d| drive(Integer(d)) }
    need(pos == endpoint,"native approach arrived at #{pos.inspect} instead of #{endpoint.inspect}")
  end

  def self.run
    @profile = File.realpath(ENV.fetch("BLUE_GALAR_OPENING_PROFILE"))
    saves = File.realpath(File.join(@profile,"saves"))
    token = ENV.fetch("BLUE_GALAR_OPENING_NONCE")
    mode = ENV.fetch("BLUE_GALAR_OPENING_PHASE")
    need(File.basename(@profile).casecmp?("blue-mapid-galar-postwick-r01-profile") &&
      File.dirname(saves).casecmp?(@profile) && Dir.empty?(saves) &&
      token.match?(/\A[0-9a-f]{24}\z/), "not an empty isolated Windows QA profile")
    if mode == "compile"
      need(IDS.none? { |id| File.exist?("Data/Map#{id}.rxdata") } && !File.exist?(SOURCE),
           "Galar source appeared before precompile")
      File.binwrite(File.join(@profile,"baseline.txt"),[token,"prepared_without_galar"].join(","))
      return
    end
    need(mode == "walk", "wrong native phase")
    $DEBUG = false
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    $game_system.encounter_disabled = true
    infos = load_data("Data/MapInfos.rxdata")
    donor = load_data("Data/Map276.rxdata")
    need(IDS.all? { |id|
      m = load_data("Data/Map#{id}.rxdata")
      infos.key?(id) && m.tileset_id == donor.tileset_id && m.events.empty? &&
        m.encounter_list.empty?
    } && !infos.key?(7001) && !infos.key?(7023), "a non-owned map/warp was mounted")
    original = File.binread(GRAPH)
    legacy = load_data(GRAPH)
    need(legacy.is_a?(Array) && legacy.none? { |row| !(row.values_at(0,3)&IDS).empty? },
      "a Galar ID is already connected")
    begin
      trace("compile exact Postwick/Route1 seam in scratch")
      Compiler.send(:compile_connections,SOURCE)
      rows = load_data(GRAPH)
      need(rows == [CONNECTION],"compiler produced an unexpected connection")
      save_data(legacy+rows,GRAPH)
      need(load_data(GRAPH) == legacy+rows,"unexpected change to the native graph")
      MapFactoryHelper.clear
      need(MapFactoryHelper.mapsConnected?(7000,7011) &&
        MapFactoryHelper.mapsConnected?(7011,7000),"seam not reciprocal in the map factory")
      $map_factory.setup(7000)
      $game_player.moveto(25,1)
      @factory = $map_factory
      @moves = @blocks = @crosses = 0
      $scene = Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      need(pos == [7000,25,1] && idle?,"unexpected start")
      trace("physical Postwick to Route 1 crossing")
      drive(8,[7000,25,0])
      drive(8,[7011,14,25])
      drive(8,[7011,14,24])
      trace("north Route 1 cap")
      walk(TO_ROUTE_NORTH,[7011,17,1])
      drive(8,[7011,17,0],true)
      walk(TO_ROUTE_SOUTH,[7011,14,24])
      trace("physical Route 1 to Postwick crossing")
      drive(2,[7011,14,25])
      drive(2,[7000,25,0])
      drive(2,[7000,25,1])
      trace("Postwick forest cap")
      walk(TO_POSTWICK_FOREST,[7000,1,18])
      drive(4,[7000,0,18],true)
      need(@moves == 117 && @blocks == 2 && @crosses == 2 && Dir.empty?(saves),
           "native movement totals, crossing count or save isolation differ")
    ensure
      $scene.send(:disposeSpritesets) if $scene && $scene.respond_to?(:disposeSpritesets,true)
      File.binwrite(GRAPH,original)
      MapFactoryHelper.clear
    end
    need(File.binread(GRAPH) == original,"scratch connection table was not restored")
    File.binwrite(File.join(@profile,"terrain.txt"),
      [token,MARKER,7000,7011,7000,@moves,@crosses,@blocks,0].join(","))
  end
end
