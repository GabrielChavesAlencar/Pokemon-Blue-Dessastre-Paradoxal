# Linux source proof. Exact stock Item classification and bag mutation; synthetic map/event.
require "minitest/autorun"
require File.expand_path(ARGV.shift)
require_relative "../scripts/regions/KalosLostHotel"

module Settings
  BAG_MAX_PER_SLOT = 1
  BAG_POCKET_AUTO_SORT = Array.new(9, false).freeze
end
class PokemonBag
  def initialize
    @pockets = Array.new(10) { [] }
  end
  def max_pocket_size(_pocket); 1; end
end
class ItemFacade
  attr_reader :id, :move, :pocket
  def initialize(id, move, field_use)
    @id, @move, @field_use, @pocket = id, move, field_use, 9
  end
end
module GameData
  module Item
    def self.try_get(id)
      return $item_lookup&.call if id == :TM56
      ItemFacade.new(:FILLER, nil, 0) if id == :FILLER
    end
  end
end
module BlueKalosAutumnRoutes
  def self.flags; $flags; end
  def self.open?; $factory; end
end
def BlueKalosLostHotel.ready?; $ready; end
def _INTL(text); text; end
def pbMessage(text)
  $messages << text
  $during_message&.call
end
def pbReceiveItem(*)
  raise "old modal-before-add path used"
end

class FlingIssuerTest < Minitest::Test
  H = BlueKalosLostHotel
  E = Struct.new(:id, :map_id, :name, :x, :y)
  M = Struct.new(:map_id, :events)
  A = Struct.new(:x, :y, :direction, :facing) do
    def pbFacingEvent(ignore)
      raise "wrong exact contact query" unless ignore
      facing
    end
  end

  def setup
    $flags = {"kalos_hotel_r16_boulder_moved" => true}
    $factory = $ready = true
    $player = Object.new
    $item_lookup = -> { ItemFacade.new(:TM56, :FLING, 5) }
    $messages = []
    $bag = PokemonBag.new
    $during_message = nil
    @event = E.new(3602, 5095, "HOTEL_FLING", 16, 4)
    $game_map = M.new(5095, {3602 => @event})
    $game_player = A.new(16, 5, 8, @event)
  end

  def no_grant
    refute H.fling(@event)
    assert_equal 0, $bag.quantity(:TM56)
    refute $flags.key?(H::FLING_RECEIPT)
  end

  def test_wrong_wing_id_even_with_same_slot
    $game_map.map_id = @event.map_id = 5094
    no_grant
    assert_empty $messages
  end

  def test_wrong_event_or_missing_identity
    refute H.fling(@event.dup)
    $game_map.events[3602] = @event.dup
    no_grant
    assert_empty $messages
  end

  def test_wrong_position_and_facing
    $game_player.y = 6
    no_grant
    $game_player.y = 5
    $game_player.direction = 4
    no_grant
  end

  def test_existing_factory_boulder_and_ready_gates
    $flags.delete("kalos_hotel_r16_boulder_moved")
    no_grant
    $flags["kalos_hotel_r16_boulder_moved"] = true
    $factory = false
    no_grant
    $factory = true
    $ready = false
    no_grant
  end

  def test_exact_compiled_machine_and_same_profile_after_lookup
    $item_lookup = -> { ItemFacade.new(:TM56, :MUDSLAP, 5) }
    no_grant
    $item_lookup = -> { ItemFacade.new(:TM56, :FLING, 1) }
    no_grant
    $item_lookup = -> { $flags = $flags.dup; ItemFacade.new(:TM56, :FLING, 5) }
    refute H.fling(@event)
    assert_empty $messages
  end

  def test_full_native_bag_does_not_consume_receipt_and_can_retry
    assert $bag.add(:FILLER, 1)
    no_grant
    assert_match(/Abra espaço/, $messages.last)
    $bag = PokemonBag.new
    assert H.fling(@event)
    assert_equal 1, $bag.quantity(:TM56)
    assert_equal true, $flags[H::FLING_RECEIPT]
    refute H.fling(@event)
  end

  def test_receipt_commits_before_message_and_binds_original_bag
    old_bag, old_flags = $bag, $flags
    $during_message = lambda do
      assert_equal 1, old_bag.quantity(:TM56)
      assert_equal true, old_flags[H::FLING_RECEIPT]
      refute H.fling(@event)
      $bag, $flags = PokemonBag.new, {}
      $game_map = nil
    end
    assert H.fling(@event)
    assert_equal 0, $bag.quantity(:TM56)
    refute $flags.key?(H::FLING_RECEIPT)
    assert_equal 1, $messages.length
  end
end
