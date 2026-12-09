# frozen_string_literal: true
require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  CASE = "ALOLA_ROUTE01_PRIMARY_HOME_NATIVE_OK"
  BASE = "ALOLA_ROUTE01_PRIMARY_HOME_STOCK_OK"
  HOME_STAND = [6027, 11, 13].freeze
  ROUTE_STAND = [6010, 42, 37].freeze

  def self.need(ok, msg)
    raise msg unless ok
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.idle?
    !$game_player.moving? && !$game_player.jumping? && !$game_temp.player_transferring &&
      !pbMapInterpreter.running? && !$game_map.events.values.any?(&:starting)
  end

  def self.step(dir, expected, allowed=true)
    need(idle? && !$game_player.through, "movement not idle")
    need($game_player.passable?($game_player.x, $game_player.y, dir) == allowed,
         "collision mismatch from #{position.inspect}")
    $game_player.move_generic(dir, true)
    deadline = System.uptime + 12
    stable = 0
    loop do
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime < deadline, "expected #{expected.inspect}; actual #{position.inspect}")
      stable = (position == expected && idle?) ? stable + 1 : 0
      break if stable == 3
    end
  end

  def self.check_door(map, width, height, xy, params)
    raw = load_data("Data/Map#{map}.rxdata")
    need([raw.width, raw.height] == [width,height] && raw.events.keys == [1],
         "unexpected map size or an extra event")
    ev = raw.events.fetch(1)
    page = ev.pages.fetch(0)
    need([ev.x, ev.y] == xy && page.trigger == 1 && page.list.map(&:code) == [201,0] &&
         page.list.first.parameters == params, "wrong compiled door destination")
  end

  def self.run
    nonce = ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    profile = File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves = File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase == profile.downcase &&
         Dir.empty?(saves), "not an empty disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($game_map.map_id == 278 && !GameData::Species.try_get(:BULBASAUR).nil?, "Kanto baseline missing")
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    if phase == "baseline"
      need([6010,6027].none? { |id| File.exist?("Data/Map#{id}.rxdata") }, "unexpected Alola maps")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase == "seam" && [6000,6012,6028,6030].none? { |id| File.exist?("Data/Map#{id}.rxdata") },
         "unexpected neighbor activation")
    check_door(6027,22,16,[11,14],[0,6010,42,37,2,0])
    check_door(6010,68,65,[42,36],[0,6027,11,13,8,0])
    $map_factory.setup(HOME_STAND[0])
    $game_player.moveto(*HOME_STAND[1..])
    old = $scene
    $scene = Scene_Map.new
    $game_system.encounter_disabled = true
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        step(2,ROUTE_STAND)
        need($game_player.direction == 2 && $game_map.events.keys == [1], "wrong arrival or rebound")
        step(2,[6010,42,38])
        step(8,ROUTE_STAND)
        step(8,HOME_STAND)
        need($game_player.direction == 8 && $game_map.events.keys == [1] &&
             Dir.empty?(saves), "wrong home return or save modified")
      end
      File.binwrite("Data/alola-home6027-seam.txt",[nonce,CASE,6027,6010,2].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene = old
    end
  end
end
