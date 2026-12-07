# frozen_string_literal: true
require "json"
require "minitest/autorun"
require_relative "../scripts/regions/KalosUnknownDungeon"
FERRY_SOURCE = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
def _INTL(text); text; end
def pbConfirmMessage(*); $ask_count += 1; $confirmation.call; end
class VillageShoreReturnTest < Minitest::Test
  H = BlueKalosUnknownDungeon
  Event = Struct.new(:id, :map_id, :name, :x, :y, :list)
  Board = Struct.new(:map_id, :events)
  Command = Struct.new(:code, :indent, :parameters)
  Actor = Struct.new(:x, :y, :event) do
    def pbFacingEvent(ignore); raise unless ignore; event; end
  end
  Temp = Struct.new(:player_transferring)
  def setup
    data = FERRY_SOURCE
    list = data.fetch("commands").map { |c,i,p| Command.new(c,i,p.dup) }
    @event = Event.new(data.fetch("id"), data.fetch("map"), data.fetch("name"), *data.fetch("location"), list)
    $game_map = Board.new(@event.map_id, {@event.id => @event})
    $game_player = Actor.new(*data.fetch("standing"), @event)
    $game_temp = Temp.new(false)
    $ask_count = 0
    $confirmation = -> { true }
  end
  def test_west_bank_recovery_needs_no_hall_surf_or_encounter
    assert H.ferry_offer?(@event)
    assert_equal 1, $ask_count
  end
  def test_corrupted_destination_map_or_same_bank_refuses
    original = @event.list[1].parameters.dup
    [[1, 1], [2, 3], [3, 11]].each do |index, bad|
      @event.list[1].parameters.replace(original)
      @event.list[1].parameters[index] = bad
      refute H.ferry_offer?(@event)
    end
    assert_equal 0, $ask_count
  end
  def test_condition_does_not_accept_a_duplicate_or_unconditional_transfer
    @event.list[1].indent = 0
    refute H.ferry_offer?(@event)
    @event.list[1].indent = 1
    @event.list << @event.list[1].dup
    refute H.ferry_offer?(@event)
  end
  def test_transfer_command_changed_after_confirmation_is_refused
    $confirmation = -> { @event.list[1].parameters[3] = 0; true }
    refute H.ferry_offer?(@event)
    assert_equal 1, $ask_count
  end
  def test_wrong_ferry_origin_or_pending_transfer_refuses
    $game_map.map_id = @event.map_id = 5161
    refute H.ferry_offer?(@event)
    $game_map.map_id = @event.map_id = 5160
    $game_temp.player_transferring = true
    refute H.ferry_offer?(@event)
    assert_equal 0, $ask_count
  end
  def test_player_repositioning_and_cancelling_cannot_warp
    $confirmation = -> { false }
    refute H.ferry_offer?(@event)
    $confirmation = -> { $game_player.x += 1; true }
    refute H.ferry_offer?(@event)
  end
end
