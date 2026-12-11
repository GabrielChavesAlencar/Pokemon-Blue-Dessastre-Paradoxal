# frozen_string_literal: true
require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  CASE = "ALOLA_PRIMARY_V01_HOME_ROUTE_CONTENT_NATIVE_OK"
  BASE = "ALOLA_PRIMARY_V01_STOCK_OK"
  PICKUPS = {101 => [:POTION, 14, 9], 102 => [:PARALYZEHEAL, 9, 6]}.freeze
  GRANT = "ALOLA_PRIMARY_V01_TWO_NATIVE_PICKUPS_OK"
  REOPEN = "ALOLA_PRIMARY_V01_TWO_NATIVE_PICKUPS_REOPEN_OK"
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

  def self.check_door(map, width, height, xy, params, expected_ids)
    raw = load_data("Data/Map#{map}.rxdata")
    need([raw.width, raw.height] == [width,height] && raw.events.keys.sort == expected_ids,
         "unexpected map size or an extra event")
    ev = raw.events.fetch(1)
    page = ev.pages.fetch(0)
    need([ev.x, ev.y] == xy && page.trigger == 1 && page.list.map(&:code) == [201,0] &&
         page.list.first.parameters == params, "wrong compiled door destination")
  end

  # Only the display is substituted. The compiled branch, native pbItemBall,
  # ItemStorageHelper, refresh, and save/load run unchanged.
  module PickupMessages
    def pbMessage(*args, **kwargs, &block)
      return super unless AlolaHomeNative.capture_message(args[0])
      0
    end

    def pbItemBall(item, *args, **kwargs, &block)
      result = super
      AlolaHomeNative.record_item_result(item, result)
      result
    end

    private :pbMessage, :pbItemBall
  end

  def self.capture_message(message)
    return false unless @pickup_messages
    @pickup_messages << message
    true
  end

  def self.record_item_result(item, result)
    @pickup_calls << [item, result] if @pickup_calls
  end

  def self.pickup_state(id, taken)
    event = $game_map.events.fetch(id)
    need(($game_self_switches[[6010, id, "A"]] == true) == taken &&
         event.character_name == (taken ? "" : "AlolaV01ItemBallKanto"),
         "pickup #{id} switch/graphic mismatch")
  end

  def self.use_pickup(id, should_start, expected_result = nil)
    item, x, y = PICKUPS.fetch(id)
    need(position == [6010, x,y] && idle?, "incorrect pickup approach")
    $game_player.turn_up
    @pickup_messages = []
    @pickup_calls = []
    need($game_player.check_event_trigger_there([0]) == should_start, "unexpected Action result for #{item}")
    deadline = System.uptime + 12
    stable = 0
    until stable >= 4
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime < deadline, "pickup interpreter never settled: #{item}")
      stable = idle? ? stable + 1 : 0
    end
    expected_calls = should_start ? [[item, expected_result]] : []
    need(@pickup_calls == expected_calls && (should_start || @pickup_messages.empty?),
         "pickup #{item}: expected native result #{expected_calls.inspect}, got #{@pickup_calls.inspect} with #{@pickup_messages.length} messages")
  ensure
    @pickup_calls = nil
    @pickup_messages = nil
  end

  def self.with_full_pocket(item)
    pocket = GameData::Item.get(item).pocket
    sizes = Settings::BAG_MAX_POCKET_SIZE
    test_sizes = sizes.dup
    test_sizes[pocket-1] = 1
    cap = Settings::BAG_MAX_PER_SLOT
    Settings.send(:remove_const, :BAG_MAX_POCKET_SIZE)
    Settings.const_set(:BAG_MAX_POCKET_SIZE, test_sizes.freeze)
    need($bag.add(item, cap) && $bag.quantity(item) == cap && !$bag.can_add?(item),
         "could not saturate the scratch pocket using native bag methods")
    yield cap
    need($bag.remove(item, cap) && $bag.quantity(item) == 0, "scratch pocket cleanup failed")
  ensure
    if sizes && Settings::BAG_MAX_POCKET_SIZE != sizes
      Settings.send(:remove_const, :BAG_MAX_POCKET_SIZE)
      Settings.const_set(:BAG_MAX_POCKET_SIZE, sizes)
    end
  end

  def self.pickup_scene(fence)
    old = $scene
    $scene = Scene_Map.new
    $game_system.encounter_disabled = true
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(fence)) { yield }
  ensure
    $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    $scene = old
  end

  def self.run_pickups(phase, nonce, saves, profile)
    Object.prepend(PickupMessages)
    AlolaIkiSeamSaveBoundary.install!
    slot = File.expand_path(SaveData.get_full_path("File A"))
    need(File.dirname(slot).casecmp?(saves), "slot is not inside scratch saves")
    if phase == "pickup_grant"
      need(Dir.empty?(saves), "scratch slot already used")
      Game.start_new
      need($game_map.map_id == 278, "stock start changed")
      $map_factory.setup(6010)
      _,x,y = PICKUPS.fetch(101)
      $game_player.moveto(x,y)
      pickup_scene(saves) do
        pickup_state(101,false)
        with_full_pocket(:POTION) do |cap|
          use_pickup(101,true,false)
          pickup_state(101,false)
          need($bag.quantity(:POTION) == cap, "failed pickup mutated full bag")
        end
        PICKUPS.each do |id,(item,px,py)|
          $game_player.moveto(px,py)
          need($bag.quantity(item) == 0, "unexpected initial pickup inventory")
          pickup_state(id,false)
          use_pickup(id,true,true)
          pickup_state(id,true)
          use_pickup(id,false)
          need($bag.quantity(item) == 1, "pickup was not granted exactly once")
        end
      end
      # Anchors of the four land groups will be selected against these real
      # terrain positions, not against the decorative preview colors.
      grass = []
      $game_map.height.times do |y0|
        $game_map.width.times do |x0|
          grass << [x0,y0] if $game_map.terrain_tag(x0,y0).land_wild_encounters
        end
      end
      need(!grass.empty? && grass.length < $game_map.width * $game_map.height,
           "no distinguishable native grass terrain")
      File.binwrite("Data/alola-primary-v01-6010-grass.csv", grass.map { |xy| xy.join(",") }.join("\n")+"\n")
      need(Dir.empty?(saves) && Game.save("File A", safe:true) &&
           Dir.children(saves) == [File.basename(slot)] &&
           SaveData.valid?(SaveData.read_from_file(slot)), "native scratch save not written")
      marker = GRANT
    else
      need(phase == "pickup_reopen" && Dir.children(saves) == [File.basename(slot)] &&
           File.file?(slot) && !File.symlink?(slot), "missing exact disposable slot")
      before = File.binread(slot)
      data = SaveData.read_from_file(slot)
      need(SaveData.valid?(data), "scratch save invalid before reopen")
      SaveData.mark_values_as_unloaded
      Game.load(data)
      need($scene.is_a?(Scene_Map) && position == [6010,9,6], "native load did not restore location")
      fence = File.join(profile,"pickup-fence")
      Dir.mkdir(fence)
      pickup_scene(fence) do
        PICKUPS.each do |id,(item,px,py)|
          $game_player.moveto(px,py)
          pickup_state(id,true)
          use_pickup(id,false)
          need($bag.quantity(item) == 1, "reopen restored or duplicated the pickup")
        end
      end
      need(Dir.empty?(fence) && Dir.children(saves) == [File.basename(slot)] &&
           File.binread(slot) == before, "cold load rewrote a save")
      marker = REOPEN
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt", [nonce,marker,6010,2].join(","))
    puts marker
  end

  def self.run
    nonce = ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    profile = File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves = File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase == profile.downcase, "not an empty disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    return run_pickups(phase, nonce, saves, profile) if %w[pickup_grant pickup_reopen].include?(phase)
    need(Dir.empty?(saves), "opening test must not have a save")
    Game.start_new
    need($game_map.map_id == 278 && !GameData::Species.try_get(:BULBASAUR).nil?, "Kanto baseline missing")
    if phase == "baseline"
      need([6010,6027].none? { |id| File.exist?("Data/Map#{id}.rxdata") }, "unexpected Alola maps")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase == "seam" && [6000,6012,6028,6030].none? { |id| File.exist?("Data/Map#{id}.rxdata") },
         "unexpected neighbor activation")
    check_door(6027,22,16,[11,14],[0,6010,42,37,2,0],[1,101,102,103,104])
    check_door(6010,68,65,[42,36],[0,6027,11,13,8,0],[1,2,3,101,102])
    house=load_data("Data/Map6027.rxdata")
    road=load_data("Data/Map6010.rxdata")
    need(house.events[101].pages[0].graphic.character_name=="AlolaV01MomKanto" &&
         house.events[102].pages[0].graphic.character_name=="AlolaV01MeowthKanto",
         "invalid compiled house sprites")
    [101,102].each do |id|
      ev=road.events.fetch(id)
      need(ev.pages[0].list.map(&:code)==[111,123,412,0] &&
           ev.pages[1].condition.self_switch_valid &&
           ev.pages[0].graphic.character_name=="AlolaV01ItemBallKanto",
           "invalid compiled native pickup")
    end
    steps=File.readlines("Data/alola-primary-v01-home-walk.txt",chomp:true).map { |line| line.split.map { |n| Integer(n) } }
    need(steps.length.between?(10,100), "invalid spawn path witness")
    $map_factory.setup(HOME_STAND[0])
    $game_player.moveto(17,4)
    old = $scene
    $scene = Scene_Map.new
    $game_system.encounter_disabled = true
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        steps.each do |direction,x,y|
          step(direction,[6027,x,y])
        end
        need(position==HOME_STAND, "initial spawn path does not reach the door")
        step(2,ROUTE_STAND)
        need($game_player.direction == 2 && $game_map.events.keys.sort == [1,2,3,101,102], "wrong arrival or rebound")
        step(2,[6010,42,38])
        step(8,ROUTE_STAND)
        step(8,HOME_STAND)
        need($game_player.direction == 8 && $game_map.events.keys.sort == [1,101,102,103,104] &&
             Dir.empty?(saves), "wrong home return or save modified")
      end
      File.binwrite("Data/alola-home6027-seam.txt",[nonce,CASE,6027,6010,2,steps.length].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene = old
    end
  end
end
