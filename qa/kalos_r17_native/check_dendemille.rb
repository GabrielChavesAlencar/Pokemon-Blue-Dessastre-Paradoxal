# QA only, using the real RMXP interpreter; no save, installer, Frost fight, or mount.
# Dendemille's upstream chain is represented only as in-memory fixture state.
module BlueKalosDendemille
  def self.flags; @flags ||= {}; end
  def self.open?; true; end
end

module KalosR17DryWindowsProof
  def self.check(ok, message)
    raise "Dendemille native fixture: #{message}" unless ok
  end

  def self.run
    scratch = File.realpath(ENV.fetch("KALOS_R17_DRY_OVERLAY"))
    check(File.basename(scratch) == "kalos-r17-dendemille-overlay", "unexpected fixture")
    check(!defined?(BlueKalosFrostCavern) && !defined?(BlueKalosRoute17Trail), "unexpected preloaded Kalos")
    load File.join(scratch, "KalosFrostCavern.rb")
    load File.join(scratch, "KalosRoute17Trail.rb")
    # Capture only the fixture gate's modal message so engine input need not be synthesized.
    # The native touch, conditional commands and transfer remain unchanged.
    def BlueKalosRoute17Trail.pbMessage(message)
      @fixture_messages ||= []
      @fixture_messages << message
    end
    def BlueKalosRoute17Trail.message_count
      (@fixture_messages || []).length
    end
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"), "cannot start neutral runtime")
    Game.start_new
    $game_system.encounter_disabled = true
    readiness = BlueKalosRoute17Trail::READY_FILE
    frost = BlueKalosFrostCavern::READY_FILE
    check(!File.exist?(readiness) && !File.exist?(frost), "base unexpectedly contains Kalos receipts")
    check(!Input.press?(Input::CTRL), "no debug bypass")
    touch(299, 5, 33, 17, 6, denied: true)
    File.write(readiness, BlueKalosRoute17Trail::READY_VALUE)
    File.write(frost, BlueKalosFrostCavern::READY_VALUE)
    touch(299, 5, 33, 17, 6, denied: true)
    local = BlueKalosDendemille.flags
    %w[guard patrol mable].each { |k| local["kalos_frost_#{k}_won"] = true }
    touch(299, 5, 33, 17, 6, denied: true)
    local["kalos_frost_abomasnow_safe"] = true
    touch(299, 5, 33, 17, 6, target: [297, 1, 13])
    File.delete(readiness)
    File.delete(frost)
    check(!BlueKalosRoute17Trail.open?, "fixture must close again")
    touch(297, 2, 1, 13, 4, target: [299, 33, 17])
    check(BlueKalosRoute17Trail.message_count == 3, "every denial must run the genuine message")
    File.write(File.join(scratch, "native-proof.txt"), "KALOS_R17_DENDEMILLE_GUARD_OK:3_DENIED_1_FORWARD_1_RETURN")
  end

  def self.touch(map, event_id, x, y, dir, target: nil, denied: false)
    $map_factory.setup(map)
    event = $game_map.events[event_id]
    check(event && event.trigger == 1 && event.y == y && event.x == x + (dir == 6 ? 1 : -1), "native gate missing")
    $game_player.moveto(x, y)
    $game_map.events.each_value(&:clear_starting)
    scene, previous_scene = Scene_Map.new, $scene
    messages = BlueKalosRoute17Trail.message_count
    begin
      $scene = scene
      scene.send(:createSpritesets)
      $game_player.move_generic(dir, true)
      stop = System.uptime + 4
      until event.starting || System.uptime >= stop
        break unless $game_player.moving? || $game_player.jumping?
        Graphics.update
        $game_player.update
      end
      check(event.starting, "native step did not start gate")
      stop = System.uptime + 8
      loop do
        Graphics.update
        Input.update
        scene.update
        actual = [$game_map.map_id, $game_player.x, $game_player.y]
        if denied
          check($game_map.map_id == map, "closed transfer unexpectedly opened")
          break if BlueKalosRoute17Trail.message_count == messages + 1
        elsif actual == target && !$game_player.moving? && !$game_player.jumping?
          break
        end
        check(System.uptime < stop, "no native conditional command result")
      end
    ensure
      scene.send(:disposeSpritesets)
      $scene = previous_scene
    end
  end
end
