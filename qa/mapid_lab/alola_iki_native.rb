# Injected only into the disposable Windows Actions copy.
module AlolaIkiNative
  MARKER = "MAPID_ALOLA_AP02_NATIVE_IKI_STAIRS_AND_PORTS_OK"
  ID = 6000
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
    nonce = ENV.fetch("BLUE_ALOLA_IKI_NONCE")
    profile = File.realpath(ENV.fetch("BLUE_ALOLA_IKI_PROFILE"))
    saves = File.realpath(File.join(profile, "saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase == profile.downcase &&
         Dir.empty?(saves), "not an empty disposable Windows profile")
    SaveData.send(:remove_const, :SAVE_DIR)
    SaveData.const_set(:SAVE_DIR, saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    $game_system.encounter_disabled = true
    $map_factory.setup(ID)
    $game_player.moveto(14, 25)
    need(position == [ID, 14, 25] && [$game_map.width, $game_map.height] == [29, 27] &&
         $game_map.events.empty?, "engine did not load the sealed authored map")
    @factory = $map_factory
    @walk = @blocked = 0
    old_scene = $scene
    $scene = Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      step(2, [ID, 14, 25], false)                # closed Route 1 edge
      go_to(14, 20)
      go_to(8, 20)
      step(4, [ID, 8, 20], false)                 # west facade, not a door
      go_to(14, 20)
      go_to(14, 9)                              # climbs terrace via the center
      go_to(14, 1)
      step(8, [ID, 14, 1], false)                 # sealed Mahalo edge
      go_to(14, 12)
      go_to(17, 12)
      step(2, [ID, 17, 12], false)                # cannot jump around stairs
      go_to(14, 12)
      go_to(14, 25)                             # descend back to start on foot
      need(@walk == 66 && @blocked == 4 && Dir.empty?(saves), "native totals or save isolation differ")
      File.binwrite("Data/blue-alola-iki-pass.txt", [nonce, MARKER, ID, @walk, @blocked].join(","))
      puts MARKER
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets, true)
      $scene = old_scene
    end
  end
end
