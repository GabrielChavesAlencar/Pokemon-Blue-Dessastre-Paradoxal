# frozen_string_literal: true
require "json"
require "minitest/autorun"
require_relative "../scripts/regions/KalosRoute13Fly"
source = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
module BlueKalosCoumarineGym
  def self.flags; $state; end
end
module BlueRegionalPolicy
  def self.kalos_fly_context?; true; end
end
module HiddenMoveHandlers
  def self.triggerUseMove(move, flyer)
    $transfers << [move, flyer, $game_temp.fly_destination]
    $on_travel&.call
    $game_map = FlyBoardTest::Board.new(5037, {})
  end
end
module GameData
  module MapMetadata
    def self.try_get(id); Struct.new(:outdoor_map).new([5037, 5140].include?(id)); end
  end
end
module BlueKalosFlyBindings
  LANDINGS = [["SHALOUR", "Shalour", 5140, 26, 7], ["COUMARINE_ALTA", "Coumarine", 5037, 23, 9]]
end
def BlueKalosRoute13Fly.policy_enabled?; true; end
def pbCanFly?(flyer = nil, show = false); true; end
def _INTL(text); text; end
def pbMessage(*); $choice.call; end
R13_BOARD_SOURCE = source
class FlyBoardTest < Minitest::Test
  H = BlueKalosRoute13Fly
  Event = Struct.new(:map_id, :id, :name, :x, :y)
  Board = Struct.new(:map_id, :events)
  Actor = Struct.new(:npc) do
    def pbFacingEvent(ignore); raise unless ignore; npc; end
  end
  Trainer = Struct.new(:party)
  Temp = Struct.new(:fly_destination, :player_transferring)
  class Bird
    def egg?; false; end
    def fainted?; false; end
    def hasMove?(name); name == :FLY; end
  end
  def setup
    @event = Event.new(*R13_BOARD_SOURCE)
    $game_map = Board.new(@event.map_id, {@event.id => @event})
    $game_player = Actor.new(@event)
    @flyer = Bird.new
    $player = Trainer.new([@flyer])
    $game_temp = Temp.new(nil, false)
    $state = {H::VISITS => {"COUMARINE_ALTA" => true}}
    $choice = -> { 0 }
    $on_travel = nil
    $transfers = []
  end
  def test_native_callback_only_on_valid_original_board
    assert H.board(5121)
    assert_equal [[:FLY, @flyer, [5037, 23, 9]]], $transfers
    assert_nil $game_temp.fly_destination
  end
  def test_new_pending_destination_is_not_overwritten
    other = [104, 1, 1]
    $choice = -> { $game_temp.fly_destination = other; 0 }
    refute H.board(5121)
    assert_same other, $game_temp.fly_destination
    assert_empty $transfers
  end
  def test_swap_of_map_actor_or_temp_during_menu_is_not_reused
    original_map, original_actor, original_temp = $game_map, $game_player, $game_temp
    [
      -> { $game_map = original_map.dup },
      -> { $game_player = original_actor.dup },
      -> { $game_temp = original_temp.dup },
    ].each do |change|
      $game_map, $game_player, $game_temp = original_map, original_actor, original_temp
      $choice = -> { change.call; 0 }
      refute H.board(5121)
    end
    assert_empty $transfers
  end
  def test_original_flyer_must_still_be_available
    $choice = -> { $player.party[0] = Bird.new; 0 }
    refute H.board(5121)
    assert_empty $transfers
  end
  def test_false_map_or_faced_clone_cannot_open_menu
    $choice = -> { flunk "wrong board opened menu" }
    $game_map.map_id = @event.map_id = 5120
    refute H.board(5120)
    $game_map.map_id = @event.map_id = 5121
    $game_player.npc = @event.dup
    refute H.board(5121)
  end
  def test_reentrant_prompt_and_native_replacement_remain_safe
    replacement = [51, 2, 3]
    $choice = -> { refute H.board(5121); 0 }
    $on_travel = -> { $game_temp.fly_destination = replacement }
    assert H.board(5121)
    assert_same replacement, $game_temp.fly_destination
    assert_equal 1, $transfers.length
  end
end
