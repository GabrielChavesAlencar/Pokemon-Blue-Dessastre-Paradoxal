# frozen_string_literal: true
require "json"
require "minitest/autorun"
require "tmpdir"
require_relative "../scripts/regions/KalosLostHotel"
require_relative "../scripts/regions/KalosLaverreGym"

pins = JSON.parse(File.read(ARGV.shift, encoding: "utf-8"))
raise "wrong hotel wings" unless pins.fetch("maps").filter_map { |row|
  [row.fetch("id"), row.fetch("symbol")] if [5094, 5095].include?(row.fetch("id"))
}.to_h == {5094 => "LOST_HOTEL_NORTE", 5095 => "LOST_HOTEL_SUL"}

module BlueKalosAutumnRoutes
  def self.flags; $hotel_flags; end
  def self.open?; $factory_safe; end
end
module BlueKalosOpening
  def self.has_partner?; true; end
end
# Only model the prior gym authorization and native result. Keep its real
# native_win? implementation, including exact trainer arguments + battle rules.
def BlueKalosLaverreGym.gym_open?; true; end
module BattleCreationHelperMethods
  def self.skip_battle?; $skip; end
end
def setBattleRule(*args); $game_temp.battle_rules.concat(args); end
module TrainerBattle
  def self.start_core(*args)
    $battles << [args, $game_temp.battle_rules.dup]
    $game_temp.clear_battle_rules
    $during_battle&.call
    $outcome
  end
end

class HotelWingBattleTest < Minitest::Test
  H = BlueKalosLostHotel
  Event = Struct.new(:id, :map_id, :name, :x, :y)
  Board = Struct.new(:map_id, :events)
  Actor = Struct.new(:x, :y, :direction, :facing) do
    def pbFacingEvent(ignore_interpreter)
      raise "expected interpreter contact" unless ignore_interpreter
      facing
    end
  end
  BattleTemp = Struct.new(:battle_rules) do
    def clear_battle_rules; battle_rules.clear; end
  end

  def setup
    @cwd = Dir.pwd
    @dir = Dir.mktmpdir
    Dir.chdir(@dir)
    Dir.mkdir("Data")
    File.write(H::READY_FILE, H::READY_VALUE)
    $player = Object.new
    $hotel_flags = {}
    $factory_safe = true
    $skip = false
    $outcome = 1
    $battles = []
    $during_battle = nil
    $game_temp = BattleTemp.new([])
    visit(5094, 3601, "HOTEL_PUNK_RUI", 7, 10)
  end

  def teardown
    Dir.chdir(@cwd)
    File.unlink(File.join(@dir, H::READY_FILE))
    Dir.rmdir(File.join(@dir, "Data"))
    Dir.rmdir(@dir)
  end

  def visit(map, slot, name, x, y)
    @event = Event.new(slot, map, name, x, y)
    $game_map = Board.new(map, {slot => @event})
    $game_player = Actor.new(x, y + 1, 8, @event)
  end

  def won?(key)
    $hotel_flags["kalos_hotel_#{key}_won"] == true
  end

  def test_correct_native_trainers_and_no_repeat
    assert H.battle(:rui)
    assert won?(:rui)
    refute H.battle(:rui)
    visit(5094, 3602, "HOTEL_PUNK_LIA", 18, 7)
    assert H.battle(:lia)
    assert won?(:lia)
    assert_equal [
      [[:BLUE_KALOS_HOTEL_PUNK_M, "Rui", 0], ["single", "nopartner", "cannotLose", "outcome", -1]],
      [[:BLUE_KALOS_HOTEL_PUNK_F, "Lia", 0], ["single", "nopartner", "cannotLose", "outcome", -1]],
    ], $battles
  end

  def test_south_trainer_requires_actual_south_and_boulder_receipt
    $hotel_flags["kalos_hotel_r16_boulder_moved"] = true
    refute H.battle(:teo)
    visit(5095, 3601, "HOTEL_PUNK_TEO", 8, 9)
    $hotel_flags.clear
    refute H.battle(:teo)
    assert_empty $battles
    $hotel_flags["kalos_hotel_r16_boulder_moved"] = true
    assert H.battle(:teo)
    assert won?(:teo)
    refute H.battle(:rui)
    assert_equal 1, $battles.length
    assert_equal [:BLUE_KALOS_HOTEL_PUNK_M, "Teo", 0], $battles.first[0]
  end

  def test_wrong_position_or_copied_event_cannot_trigger
    $game_player.y += 1
    refute H.battle(:rui)
    $game_player.y -= 1
    $game_player.facing = @event.dup
    refute H.battle(:rui)
    assert_empty $battles
    refute won?(:rui)
  end

  def test_ordinary_losses_and_debug_skip_do_not_set_receipt
    $skip = true
    refute H.battle(:rui)
    assert_empty $battles
    $skip = false
    $outcome = 2
    refute H.battle(:rui)
    refute won?(:rui)
    $outcome = 1
    assert H.battle(:rui)
    assert won?(:rui)
  end

  def test_native_victory_after_map_change_is_not_a_hotel_receipt
    $during_battle = -> { visit(5125, 3601, "HOTEL_R16_BOULDER", 25, 10) }
    refute H.battle(:rui)
    refute won?(:rui)
    assert_equal 1, $battles.length
  end

  def test_replacement_of_same_event_slot_after_battle_does_not_count
    $during_battle = -> { visit(5094, 3601, "HOTEL_PUNK_RUI", 7, 10) }
    refute H.battle(:rui)
    refute won?(:rui)
  end

  def test_no_nested_duel_while_running
    $during_battle = -> { refute H.battle(:rui) }
    assert H.battle(:rui)
    assert won?(:rui)
    assert_equal 1, $battles.length
  end
end
