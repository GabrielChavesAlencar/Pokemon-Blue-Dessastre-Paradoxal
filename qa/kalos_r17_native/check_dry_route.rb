# Runs only through the sacrificial fixture Game.exe bootstrap.
module KalosR17DryWindowsProof
  def self.check(ok, message)
    raise "Kalos dry fixture: #{message}" unless ok
  end

  def self.run
    scratch = File.realpath(ENV.fetch("KALOS_R17_DRY_OVERLAY"))
    check(File.basename(scratch) == "kalos-r17-dry-overlay", "unexpected QA scope")
    rows = File.readlines(File.join(scratch, "transfers.csv"), chomp: true)
               .map { |line| line.split(",").map { |v| Integer(v, 10) } }
    check(rows.length == 2 && rows.all? { |row| row.length == 7 } &&
          rows.map { |row| [row[0], row[4]] }.sort == [[297, 298], [298, 297]], "invalid two-way link fixture")
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"), "cannot select neutral start")
    Game.start_new
    $game_system.encounter_disabled = true
    dirs = {[0, 1] => 2, [-1, 0] => 4, [1, 0] => 6, [0, -1] => 8}
    rows.each do |map, id, x, y, destination, dx, dy|
      $map_factory.setup(map)
      event = $game_map.events[id]
      check(event && event.trigger == 1 && $game_map.events.keys.sort == [1], "native dry portal missing")
      dir = dirs[[event.x - x, event.y - y]]
      check(dir && $game_map.valid?(x, y), "invalid approach")
      $game_player.moveto(x, y)
      $game_map.events.each_value(&:clear_starting)
      scene, previous_scene = Scene_Map.new, $scene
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
        check(event.starting, "native step did not start touch event")
        deadline = System.uptime + 8
        loop do
          Graphics.update
          Input.update
          scene.update
          break if $game_map.map_id == destination && [$game_player.x, $game_player.y] == [dx, dy] &&
                   !$game_player.moving? && !$game_player.jumping?
          check(System.uptime < deadline, "native dry transfer did not land")
        end
      ensure
        scene.send(:disposeSpritesets)
        $scene = previous_scene
      end
    end
    $map_factory.setup(298)
    $game_player.moveto(29, 17)
    check(!Input.press?(Input::CTRL), "fixture must not use debug bypass")
    check(!$game_player.passable?(29, 17, 6), "unapproved deep snow opened")
    File.write(File.join(scratch, "native-proof.txt"), "KALOS_R17_TWO_NATIVE_DRY_TRANSFERS_OK:2")
  end
end
