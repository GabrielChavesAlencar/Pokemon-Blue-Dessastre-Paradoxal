# Injected exclusively into the fresh Cabo Poco Windows Actions fixture.
module PaldeaCaboPocoNative
  MARKER = "MAPID_PALDEA_CP02_NATIVE_CABO_POCO_TERRACES_AND_COAST_OK"
  ID = 8000
  DELTAS = { 2=>[0,1], 4=>[-1,0], 6=>[1,0], 8=>[0,-1] }.freeze

  def self.need(ok, message)
    raise message unless ok
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.step(direction, x, y, allowed)
    before = position
    dx, dy = DELTAS.fetch(direction)
    expected = allowed ? [ID, before[1]+dx, before[2]+dy] : before
    need(before[0] == ID && !($DEBUG || $game_player.through) &&
         !$game_temp.player_transferring && !pbMapInterpreter.running?,
         "native state drift before #{before.inspect}")
    need([ID,x,y] == expected && $game_player.passable?(before[1], before[2], direction) == allowed,
         "engine and route disagree near #{before.inspect} direction #{direction} (expected #{allowed})")
    $game_player.move_generic(direction, true)
    deadline = System.uptime + 4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline, "native motion timed out")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    need(position == expected && $map_factory.equal?(@factory) && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?, "native movement expected #{expected.inspect}, got #{position.inspect}")
    allowed ? @walk += 1 : @blocked += 1
  end

  def self.run
    nonce = ENV.fetch("BLUE_PALDEA_CABO_POCO_NONCE")
    profile = File.realpath(ENV.fetch("BLUE_PALDEA_CABO_POCO_PROFILE"))
    saves = File.realpath(File.join(profile, "saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase == profile.downcase &&
         Dir.empty?(saves), "not an empty disposable Windows profile")
    SaveData.send(:remove_const, :SAVE_DIR)
    SaveData.const_set(:SAVE_DIR, saves.freeze)
    art, spawn, steps = load_data("Data/blue-paldea-cabo-poco-native-route.dat")
    raw = load_data("Data/Map8000.rxdata")
    infos = load_data("Data/MapInfos.rxdata")
    need(raw.tileset_id == art && infos.fetch(ID).name == "Cabo Poco" && spawn == [13,12] &&
         steps.count { |n| n[3] } == 132 && steps.size == 138, "wrong native fixture or route")
    SaveData.initialize_bootup_values
    Game.start_new
    $DEBUG = false               # native walking without the compiler debug bypass
    $game_system.encounter_disabled = true
    $map_factory.setup(ID)
    $game_player.moveto(*spawn)
    need(position == [ID,*spawn] && [$game_map.width,$game_map.height] == [46,34] &&
         $game_map.events.empty? && !($DEBUG || $game_player.through),
         "unexpected fixture in engine: pos=#{position.inspect} " +
         "size=#{[$game_map.width,$game_map.height].inspect} events=#{$game_map.events.size} " +
         "debug=#{$DEBUG.inspect} through=#{$game_player.through.inspect}")
    @factory = $map_factory
    @walk = @blocked = 0
    protected = ["Data/Map276.rxdata", "Data/Map278.rxdata", "Data/Tilesets.rxdata", "Data/Map8000.rxdata"]
    before_walk = protected.map { |f| File.binread(f) }
    old_scene = $scene
    $scene = Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      steps.each_with_index do |(d,x,y,allowed), i|
        File.binwrite(File.join(profile, "walk-stage.txt"), "#{i}: #{position.inspect} -> #{[x,y].inspect}")
        step(d,x,y,allowed)
      end
      need(position == [ID,*spawn] && @walk == 132 && @blocked == 6 && Dir.empty?(saves),
           "native route did not finish at the exact spawn without a save")
      need(protected.map { |f| File.binread(f) } == before_walk,
           "walking rewrote a protected map or shared Kanto palette")
      File.binwrite("Data/blue-paldea-cabo-poco-pass.txt", [nonce,MARKER,ID,@walk,@blocked].join(","))
      puts MARKER
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene = old_scene
    end
  end
end
