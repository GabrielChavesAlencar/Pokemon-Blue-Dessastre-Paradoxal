# Injected only into the disposable Windows Actions copy.
module AlolaRoute01Windows
  MARKER = "MAPID_ALOLA_AP03B_NATIVE_ROUTE01_DRY_ASCENT_AND_CAPS_OK"
  ID = 6010
  def self.need(ok, message)
    raise message unless ok
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.step(direction, expect, allowed = true)
    before = position
    need(before[0] == ID && !$game_player.through && !$game_temp.player_transferring,
         "native state drift before #{before.inspect}")
    need($game_player.passable?(before[1], before[2], direction) == allowed,
         "unexpected engine passage #{before.inspect}/#{direction}")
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
    need(position == expect && $map_factory.equal?(@factory) && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?, "native movement expected #{expect.inspect}, got #{position.inspect}")
    allowed ? @walk += 1 : @blocked += 1
  end

  def self.go_to(x, y)
    while position[1] != x
      direction = position[1] < x ? 6 : 4
      step(direction, [ID, position[1] + (direction == 6 ? 1 : -1), position[2]])
    end
    while position[2] != y
      direction = position[2] < y ? 2 : 8
      step(direction, [ID, position[1], position[2] + (direction == 2 ? 1 : -1)])
    end
  end

  def self.run
    nonce = ENV.fetch("BLUE_ALOLA_ROUTE01_NONCE")
    profile = File.realpath(ENV.fetch("BLUE_ALOLA_ROUTE01_PROFILE"))
    saves = File.realpath(File.join(profile, "saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase == profile.downcase &&
         Dir.empty?(saves), "not an empty disposable Windows profile")
    SaveData.send(:remove_const, :SAVE_DIR)
    SaveData.const_set(:SAVE_DIR, saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($data_system.start_map_id == 278 && $game_map.map_id == 278 &&
         !GameData::Species.try_get(:BULBASAUR).nil?, "compiled Kanto baseline failed to boot")
    $map_factory.setup(276)
    need($game_map.map_id == 276 && $game_map.width == 50 && $game_map.height == 20,
         "compiled Kanto Pallet tileset owner failed to boot")
    phase = ENV.fetch("BLUE_ALOLA_ROUTE01_PHASE")
    if phase == "baseline"
      need(!File.exist?("Data/Map6010.rxdata") && Dir.empty?(saves),
           "Route 1 must not exist during Kanto-only compilation")
      File.binwrite("Data/blue-alola-route01-baseline.txt", [nonce, "MAPID_ALOLA_AP03B_NATIVE_KANTO_BASELINE_OK", 276, 278].join(","))
      return
    end
    need(phase == "route" && File.exist?("Data/Map6010.rxdata"), "unknown or missing native stage")
    $game_system.encounter_disabled = true
    $map_factory.setup(ID)
    $game_player.moveto(32, 24)
    need(position == [ID, 32, 24] && [$game_map.width, $game_map.height] == [34, 29] &&
         $game_map.events.empty?, "engine did not load the sealed authored map")
    @factory = $map_factory
    @walk = @blocked = 0
    old_scene = $scene
    $scene = Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      step(6, [ID, 32, 24], false)  # closed outskirts exit
      go_to(18, 24)
      go_to(18, 17)
      go_to(14, 17)
      go_to(14, 14)
      go_to(26, 14)
      step(6, [ID, 26, 14], false)  # overlook is closed to the ravine/water
      go_to(14, 14)
      go_to(14, 10)
      go_to(7, 10)
      go_to(7, 5)
      go_to(10, 5)
      step(8, [ID, 10, 5], false)   # can't climb the side of the terrace
      go_to(7, 5)
      go_to(7, 1)
      step(8, [ID, 7, 1], false)    # closed Iki Town exit
      go_to(7, 10)
      go_to(14, 10)
      go_to(14, 17)
      go_to(18, 17)
      go_to(18, 24)
      go_to(32, 24)
      need(@walk == 126 && @blocked == 4 && Dir.empty?(saves), "native totals or save isolation differ")
      File.binwrite("Data/blue-alola-route01-pass.txt", [nonce, MARKER, ID, @walk, @blocked].join(","))
      puts MARKER
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets, true)
      $scene = old_scene
    end
  end
end
