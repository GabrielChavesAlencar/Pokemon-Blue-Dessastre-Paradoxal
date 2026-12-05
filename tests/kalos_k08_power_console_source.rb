# Source-only. No save, map materialization, distributor or Game.exe.
require "minitest/autorun"
require_relative "../scripts/regions/KalosPowerGenerator"
require_relative "../scripts/regions/KalosLumioseNorth"
require_relative "../scripts/regions/KalosPrismTower"

Grid = BlueKalosPowerGenerator
module BlueKalosOpening
  def self.regional_state; $flags; end
end
def BlueKalosLumioseNorth.ready?; true; end
def BlueKalosPrismTower.ready?; true; end
module BlueKalosPowerPlant
  def self.flags; $flags; end
  def self.hall_open?; true; end
end
module GameData
  module Item
    def self.try_get(id)
      return nil if $no_item || id != :FULLRESTORE
      Struct.new(:id,:portion_name_plural).new(id,"Full Restores")
    end
  end
end
def Grid.ready?; !$not_ready; end
def _INTL(msg,*); msg; end
def pbMessage(msg)
  $messages << msg
  $message_hook&.call(msg)
end
def pbConfirmMessage(_)
  $confirms += 1
  $confirm_hook&.call
  $confirmed
end
Op = Struct.new(:code,:parameters)
Event = Struct.new(:id,:name,:map_id,:x,:y,:list)
Map = Struct.new(:map_id,:events)
Actor = Struct.new(:x,:y,:event) do
  def pbFacingEvent(value); event if value; end
end

class Bag
  attr_accessor :capacity, :during_add
  attr_reader :writes
  def initialize
    @count, @capacity, @writes = 3, 2, 0
  end
  def quantity(id); id == :FULLRESTORE ? @count : -1; end
  def add_all(id,n)
    return false unless id == :FULLRESTORE && n <= @capacity
    @writes += 1
    @count += n
    @during_add&.call
    true
  end
end

class KalosPowerContext < Minitest::Test
  def setup
    $messages, $confirms, $confirmed = [], 0, true
    $confirm_hook = $message_hook = $no_item = $not_ready = nil
    $flags = Hash[Grid::TRAINERS.values.map { |row| [row[3],true] }]
    $flags["power_plant_corridor_won"]=true
    $player=Object.new
    $bag=Bag.new
    map(5156)
  end

  def map(id, script="BlueKalosPowerGenerator.restore_grid")
    event=Event.new(2703,"KALOS_POWER_GRID_CONTROL",id,13,6,[Op.new(355,[script]),Op.new(0,[])])
    $game_map=Map.new(id,{2703=>event})
    $game_player=Actor.new(13,7,event)
  end

  def test_decline_then_confirm_once
    $confirmed=false
    refute Grid.restore_grid
    refute Grid.power_online?
    refute $flags.key?(Grid::MASKED_REWARD)
    $confirmed=true
    assert Grid.restore_grid
    assert Grid.power_online?
    assert_equal 5,$bag.quantity(:FULLRESTORE)
    assert_equal true,$flags[Grid::MASKED_VISIT]
    assert_equal true,$flags[Grid::MASKED_REWARD]
    refute Grid.restore_grid
    assert_equal 1,$bag.writes
    assert_equal 2,$confirms
  end

  def test_full_bag_keeps_energy_and_retries_reward_without_retrigger
    $bag.capacity=1
    assert Grid.restore_grid
    assert Grid.power_online?
    assert $flags[Grid::MASKED_VISIT]
    refute $flags.key?(Grid::MASKED_REWARD)
    assert_equal 3,$bag.quantity(:FULLRESTORE)
    assert_equal 0,$bag.writes
    $bag.capacity=2
    assert Grid.restore_grid
    refute Grid.restore_grid
    assert_equal 1,$confirms
    assert_equal 1,$bag.writes
    assert_equal 5,$bag.quantity(:FULLRESTORE)
    assert_equal 1,$messages.count { |s| s.start_with?("Mascarado:") }
  end

  def test_new_console_after_confirmation_cannot_switch_power
    before=$game_player.event
    $confirm_hook=lambda do
      same=before.dup
      $game_map.events[2703]=same
      $game_player.event=same
    end
    refute Grid.restore_grid
    refute Grid.power_online?
    assert_equal 0,$bag.writes
  end

  def test_current_page_or_position_shift_during_prompt_cannot_commit
    $confirm_hook=-> { $game_player.event.list=$game_player.event.list.dup }
    refute Grid.restore_grid
    $confirm_hook=-> { $game_player.y+=1 }
    refute Grid.restore_grid
    refute Grid.power_online?
  end

  def test_foreign_extended_block_and_wrong_page_are_refused
    map(2050)
    refute Grid.restore_grid
    map(5156,"BlueKalosPowerGenerator.road_status")
    refute Grid.restore_grid
    refute Grid.power_online?
    assert_equal 0,$confirms
    map(777)
    assert Grid.restore_grid
  end

  def test_swapped_bag_during_dialogue_neither_receives_gift
    initial=$bag
    other=Bag.new
    $message_hook=->(msg) { $bag=other if msg.start_with?("Mascarado:") }
    assert Grid.restore_grid
    assert Grid.power_online?
    refute $flags.key?(Grid::MASKED_VISIT)
    refute $flags.key?(Grid::MASKED_REWARD)
    assert_equal [0,0],[initial.writes,other.writes]
    $bag=initial
    $message_hook=nil
    assert Grid.restore_grid
    assert_equal [1,0],[initial.writes,other.writes]
  end

  def test_exact_native_add_keeps_receipt_if_context_swaps_inside_hook
    original=$bag
    other=Bag.new
    original.during_add=-> { $bag=other }
    assert Grid.restore_grid
    assert_equal true,$flags[Grid::MASKED_REWARD]
    assert_equal 5,original.quantity(:FULLRESTORE)
    refute $messages.any? { |s| s.include?("entregaram") }
    $bag=original
    refute Grid.restore_grid
    assert_equal [1,0],[original.writes,other.writes]
  end

  def test_real_lumiose_and_prism_handlers_depend_on_local_grid_not_reward
    refute BlueKalosLumioseNorth.north_open?
    refute BlueKalosPrismTower.entry_open?
    $bag.capacity=1
    assert Grid.restore_grid
    assert Grid.power_online?
    refute $flags.key?(Grid::MASKED_REWARD)
    assert BlueKalosLumioseNorth.north_open?
    assert BlueKalosPrismTower.entry_open?
    $flags.delete(Grid::TRAINERS[:aliana][3])
    refute BlueKalosLumioseNorth.north_open?
    refute BlueKalosPrismTower.entry_open?
  end

  def test_missing_victory_or_runtime_keeps_grid_cold
    $not_ready=true
    refute Grid.restore_grid
    $not_ready=false
    $flags.delete(Grid::TRAINERS[:aliana][3])
    refute Grid.restore_grid
    refute Grid.power_online?
    assert_equal 0,$bag.writes
    assert_equal 0,$confirms
  end
end

