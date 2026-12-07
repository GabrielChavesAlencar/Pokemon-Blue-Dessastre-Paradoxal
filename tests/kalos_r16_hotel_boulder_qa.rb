# frozen_string_literal: true
require "json"
require "minitest/autorun"
require "tmpdir"
require_relative "../scripts/regions/KalosLostHotel"

manifest = JSON.parse(File.read(ARGV.shift, encoding: "utf-8"))
raise "R16 provenance" unless manifest.fetch("maps").select { |m| m.fetch("id") == 5125 }.map { |m| m.fetch("symbol") } == ["R16"]

module BlueKalosAutumnRoutes
  def self.flags; $hotel_flags; end
  def self.open?; $factory_open; end
end
module BlueKalosCyllageField
  HM_CANDIDATES = [:HM04].freeze
  def self.strength_item?(id); id == :HM04; end
  def self.route_open?; $strength_route_open; end
end
module BlueKalosOpening
  def self.regional_state; $hotel_flags; end
end
module BlueRegions
  def self.field_access(state, region, move, usable)
    raise "incorrect regional request" unless state.equal?($hotel_flags) && region == "KALOS" && move == "STRENGTH" && usable
    $field_access
  end
end
def _INTL(text); text; end
def pbMessage(text); end

class LostHotelStrengthTest < Minitest::Test
  Event = Struct.new(:id, :map_id, :name, :x, :y)
  Map = Struct.new(:map_id, :events)
  Actor = Struct.new(:x, :y, :direction, :facing) do
    def pbFacingEvent(ignore_interpreter)
      raise "must work while the Action interpreter is active" unless ignore_interpreter
      facing
    end
  end
  NativeField = Struct.new(:strengthUsed)
  Player = Struct.new(:party)
  Mon = Struct.new(:egg?, :fainted?, :strength) do
    def hasMove?(move); move == :STRENGTH && strength; end
  end
  H = BlueKalosLostHotel
  RECEIPT = "kalos_hotel_r16_boulder_moved"

  def setup
    @original_dir = Dir.pwd
    @dir = Dir.mktmpdir
    Dir.chdir(@dir)
    Dir.mkdir("Data")
    File.write(H::READY_FILE, H::READY_VALUE)
    @event = Event.new(3601, 5125, "HOTEL_R16_BOULDER", 25, 10)
    $game_map = Map.new(5125, {3601 => @event})
    $game_player = Actor.new(25, 11, 8, @event)
    $PokemonMap = NativeField.new(false)
    $player = Player.new([Mon.new(false, false, true)])
    $bag = [:HM04]
    def $bag.has?(id); include?(id); end
    $hotel_flags = {"cyllage_strength_hm" => "HM04"}
    $factory_open = true
    $strength_route_open = true
    $field_access = :allowed
    @attempts = 0
  end

  def teardown
    Dir.chdir(@original_dir)
    File.unlink(File.join(@dir, H::READY_FILE))
    Dir.rmdir(File.join(@dir, "Data"))
    Dir.rmdir(@dir)
  end

  def strength
    -> { $PokemonMap.strengthUsed = true }
  end

  def movement
    -> { @attempts += 1; @event.y = 9 }
  end

  def no_progress
    refute H.south_open?
    refute $hotel_flags.key?(RECEIPT)
  end

  def test_requires_exact_boulder_and_facing
    refute H.push(@event.dup, strength, movement)
    $game_player.facing = @event.dup
    refute H.push(@event, strength, movement)
    @event.name = "HOTEL_PUNK_TEO"
    refute H.push(@event, strength, movement)
    assert_equal 0, @attempts
    no_progress
  end

  def test_same_event_slot_outside_route_never_pushes
    $game_map.map_id = 5124
    @event.map_id = 5124
    refute H.push(@event, strength, movement)
    assert_equal 0, @attempts
    no_progress
  end

  def test_legacy_field_requirements_are_unchanged
    $field_access = :invalid
    refute H.push(@event, strength, movement)
    $field_access = :allowed
    $player.party.first.strength = false
    refute H.push(@event, strength, movement)
    $player.party.first.strength = true
    $bag.clear
    refute H.push(@event, strength, movement)
    assert_equal 0, @attempts
    no_progress
  end

  def test_cancelled_strength_never_moves
    refute H.push(@event, -> { false }, movement)
    assert_equal 0, @attempts
    no_progress
  end

  def test_modal_changed_direction_blocks_movement
    refute H.push(@event, -> { $game_player.direction = 2; $PokemonMap.strengthUsed = true }, movement)
    assert_equal 0, @attempts
    no_progress
  end

  def test_blocked_native_move_retries_without_new_strength_prompt
    refute H.push(@event, strength, -> { @attempts += 1 })
    assert_equal 1, @attempts
    no_progress
    assert H.push(@event, -> { flunk "Strength is already enabled" }, movement)
    assert H.south_open?
    assert_equal 2, @attempts
  end

  def test_map_replacement_after_move_does_not_record_it
    refute H.push(@event, strength, -> { movement.call; $game_map = $game_map.dup })
    assert_equal 1, @attempts
    no_progress
  end

  def test_only_original_live_native_movement_opens_south_once
    attempted = -> do
      refute H.push(@event, strength, -> { flunk "nested attempt moved the boulder" })
      movement.call
    end
    assert H.hotel_open?
    assert H.push(@event, strength, attempted)
    assert H.south_open?
    assert_equal true, $hotel_flags[RECEIPT]
    refute H.push(@event, strength, movement)
    assert_equal 1, @attempts
  end

  def test_already_having_a_boulder_at_destination_does_not_open_south
    @event.y = 9
    refute H.push(@event, strength, movement)
    assert_equal 0, @attempts
    no_progress
  end
end
