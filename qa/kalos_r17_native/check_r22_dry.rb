# Disposable Windows Game.exe only; Snowbelle eligibility seeded, not played.
module BlueKalosSnowbelleGym
  def self.flags; @fixture_flags ||= {}; end
  def self.iceberg_open?; flags["fixture_iceberg"] == true; end
end

module KalosR17DryWindowsProof
  MARKER = "KALOS_R22_NATIVE_DRY_OK:2_TRANSFERS_1_DENIAL_CASCADE_SEALED"
  PORCH, R22 = 297, 298
  BANK_WALK = [[6, 13], [2, 3], [6, 8], [8, 1]].freeze
  REVERSE = {2 => 8, 4 => 6, 6 => 4, 8 => 2}.freeze

  def self.need(ok, message)
    raise "R22 dry fixture: #{message}" unless ok
  end

  def self.run
    scratch = File.realpath(ENV.fetch("KALOS_R17_DRY_OVERLAY"))
    need(File.basename(scratch) == "kalos-r22-dry-overlay", "unexpected scope")
    need(!defined?(BlueKalosFinalRoutes), "unexpected preloaded R22")
    load File.join(scratch, "KalosFinalRoutes.rb")
    def BlueKalosFinalRoutes.pbMessage(_message)
      @fixture_denials = denial_count + 1
    end
    def BlueKalosFinalRoutes.denial_count; @fixture_denials || 0; end
    SaveData.initialize_bootup_values
    need(BlueRegionStart.request_initial("DECADES"), "could not select neutral start")
    Game.start_new
    $game_system.encounter_disabled = true
    readiness = BlueKalosFinalRoutes::READY_FILE
    need(!File.exist?(readiness) && !Input.press?(Input::CTRL), "pre-mounted R22 or debug bypass")
    $map_factory.setup(PORCH)
    $game_player.moveto(21, 9)
    # Touch fails without any R22 witness. The only artificial input enabled
    # hereafter is Iceberg eligibility from the unplayed Snowbelle stage.
    with_scene { |scene| transfer(scene, 2, 6, nil) }
    $game_player.moveto(21, 9)
    File.write(readiness, BlueKalosFinalRoutes::READY_VALUE)
    BlueKalosSnowbelleGym.flags["fixture_iceberg"] = true
    with_scene { |scene| transfer(scene, 2, 6, [R22, 1, 14]) }
    with_scene do |scene|
      need($game_map.events.keys.sort == [1, 4902], "a cascade special action unexpectedly exists")
      walk(scene, BANK_WALK)
      need([$game_player.x, $game_player.y] == [22, 16], "did not reach lower bank on foot")
      $game_player.turn_generic(8)
      terrain = $game_player.pbFacingTerrainTag
      need(terrain && !terrain.waterfall && !terrain.waterfall_crest && !BlueKalosFinalRoutes.waterfall_context? &&
           !BlueKalosFinalRoutes.waterfall_allowed?, "Waterfall unexpectedly usable")
      need(!$game_player.passable?(22, 16, 8) && !Input.press?(Input::CTRL), "cascade rock passable")
      $game_player.move_generic(8, true)
      18.times { frame(scene) }
      need([$game_map.map_id, $game_player.x, $game_player.y] == [R22, 22, 16] &&
           !$game_player.moving?, "actual attempt climbed into sealed cascade")
      walk(scene, BANK_WALK.reverse.map { |dir, count| [REVERSE.fetch(dir), count] })
      need([$game_player.x, $game_player.y] == [1, 14], "could not walk back from the bank")
      File.delete(readiness)
      BlueKalosSnowbelleGym.flags.clear
      need(!BlueKalosFinalRoutes.open?, "must remain closed on return")
      transfer(scene, 1, 4, [PORCH, 21, 9])
    end
    need(BlueKalosFinalRoutes.denial_count == 1, "wrong number of gate denials")
    File.write(File.join(scratch, "native-proof.txt"), MARKER)
  end

  def self.with_scene
    scene, old = Scene_Map.new, $scene
    $scene = scene
    scene.send(:createSpritesets)
    yield scene
  ensure
    scene.send(:disposeSpritesets)
    $scene = old
  end

  def self.frame(scene)
    Graphics.update
    Input.update
    scene.update
  end

  def self.walk(scene, runs)
    steps = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}
    runs.each do |d, count|
      count.times do
        dx, dy = steps.fetch(d)
        x, y = $game_player.x, $game_player.y
        need($game_player.passable?(x, y, d), "authored dry lane is blocked at #{x},#{y}")
        $game_player.move_generic(d, true)
        deadline = System.uptime + 3
        while $game_player.moving? || $game_player.jumping?
          frame(scene)
          need(System.uptime < deadline, "slow movement at #{x},#{y}")
        end
        need([$game_map.map_id, $game_player.x, $game_player.y] == [R22, x + dx, y + dy],
             "dry lane step landed in unexpected location")
      end
    end
  end

  def self.transfer(scene, id, d, expected)
    event = $game_map.events[id]
    need(event && event.trigger == 1, "native dry portal absent")
    origin, count = $game_map.map_id, BlueKalosFinalRoutes.denial_count
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d, true)
    deadline = System.uptime + 4
    until event.starting || System.uptime >= deadline
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    need(event.starting, "physical touch did not start event")
    deadline = System.uptime + 8
    loop do
      frame(scene)
      if expected
        actual = [$game_map.map_id, $game_player.x, $game_player.y]
        break if actual == expected && !$game_player.moving? && !$game_player.jumping?
      else
        need($game_map.map_id == origin, "unauthorized R22 transfer")
        break if BlueKalosFinalRoutes.denial_count == count + 1
      end
      need(System.uptime < deadline, "no native gate outcome")
    end
  end
end
