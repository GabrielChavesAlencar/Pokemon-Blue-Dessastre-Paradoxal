# frozen_string_literal: true
require "json"
require "minitest/autorun"
require_relative "../scripts/regions/KalosRiverServices"
pin = JSON.parse(File.read(ARGV.shift, encoding: "utf-8"))
raise "wrong daycare" unless pin.fetch("maps").select { |r| r["id"] == 5044 }
                                .map { |r| r["symbol"] } == ["CRECHE_R07"]
module EventHandlers
  def self.add(*); end
end
module Settings
  DAY_CARE_POKEMON_GAIN_EXP_FROM_WALKING = true
  DAY_CARE_POKEMON_CAN_SHARE_EGG_MOVES = false
end
load ARGV.shift  # exact native DayCare.generate_egg, slots, and reset
DayCare::EggGenerator.define_singleton_method(:generate) do |mom, dad|
  $parent_calls << [mom, dad]
  $on_generate&.call
  DaycareHandoffTest::Mon.new(true, 1)
end
module BlueKalosRouteSeven
  def self.flags; $state; end
  def self.bridge_open?; true; end
end
def _INTL(text); text; end
def pbMessage(*); $texts += 1; end

class DaycareHandoffTest < Minitest::Test
  H = BlueKalosRiverServices
  Counter = Struct.new(:id, :map_id, :name, :x, :y)
  Map = Struct.new(:map_id, :events)
  Actor = Struct.new(:counter) do
    def pbFacingEvent(ignore); raise unless ignore; counter; end
  end
  Player = Struct.new(:party) do
    def party_full?; party.length >= 6; end
  end
  Mon = Struct.new(:is_egg, :level) do
    def egg?; is_egg; end
    def heal; end
    def isSpecies?(*); false; end
  end
  def setup
    @dad, @mom = Mon.new(false, 12), Mon.new(false, 13)
    @counter = Counter.new(1200, 5044, "KALOS_R07_DAYCARE_COUNTER", 8, 4)
    $game_map = Map.new(5044, {1200 => @counter})
    $game_player = Actor.new(@counter)
    $player = Player.new([Mon.new(false, 8)])
    @box = DayCare.new
    @box.slots[0].deposit(@mom)
    @box.slots[1].deposit(@dad)
    @box.egg_generated = true
    @box.step_counter = 37
    $state = {H::CARE => @box}
    $parent_calls = []
    $on_generate = nil
    $texts = 0
  end
  def test_native_generation_then_atomic_handoff_and_reset
    assert H.egg(@box)
    assert_equal [[@mom, @dad]], $parent_calls
    assert $player.party.last.egg?
    refute @box.egg_generated
    assert_equal 0, @box.step_counter
    refute H.egg(@box)
    assert_equal 1, $texts
  end
  def test_changed_player_does_not_get_an_egg_or_consume_ready_flag
    initial = $player
    $on_generate = -> { $player = Player.new([]) }
    refute H.egg(@box)
    assert_empty $player.party
    assert_equal 1, initial.party.length
    assert @box.egg_generated
    assert_equal 37, @box.step_counter
  end
  def test_changed_parent_leaves_delivery_uncommitted
    $on_generate = -> { @box.slots[0].deposit(Mon.new(false, 14)) }
    refute H.egg(@box)
    assert @box.egg_generated
    assert_equal 1, $player.party.length
  end
  def test_waiting_state_consumed_elsewhere_does_not_create_duplicate
    $on_generate = -> { @box.reset_egg_counters }
    refute H.egg(@box)
    refute @box.egg_generated
    assert_equal 1, $player.party.length
  end
  def test_other_map_and_full_party_leave_ready_egg_alone
    $game_map.map_id = @counter.map_id = 5045
    refute H.egg(@box)
    $game_map.map_id = @counter.map_id = 5044
    $player.party.concat(Array.new(5) { Mon.new(false, 8) })
    refute H.egg(@box)
    assert_empty $parent_calls
    assert @box.egg_generated
  end
  def test_partial_native_reset_failure_rolls_back_egg_and_pending_counters
    def @box.reset_egg_counters
      super
      raise IOError, "synthetic interrupted commit"
    end
    assert_raises(IOError) { H.egg(@box) }
    assert @box.egg_generated
    assert_equal 37, @box.step_counter
    assert_equal 1, $player.party.length
    assert_equal 0, $texts
  end
  def test_nested_generation_does_not_duplicate
    $on_generate = -> { refute H.egg(@box) }
    assert H.egg(@box)
    assert_equal 1, $player.party.count(&:egg?)
    assert_equal 1, $parent_calls.length
  end
end
