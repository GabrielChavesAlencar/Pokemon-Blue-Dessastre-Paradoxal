# Verify the two proposals coexist without touching the legacy facility,
# creating contest state or running callbacks during module loading.
require "minitest/autorun"

module EventHandlers
  def self.add(event, key, handler)
    raise "duplicate handler" if hooks.key?([event, key])
    hooks[[event, key]] = handler
  end
  def self.hooks; @hooks ||= {}; end
end
module BlueJohtoGoldenrod
  def self.progress; $flags; end
end
module BlueJohtoPilot
  def self.regional_state; $flags; end
end
class DayCare
  attr_reader :steps
  def initialize; @steps = 0; end
  def count; 1; end
  def update_on_step_taken; @steps += 1; end
end
def _INTL(message); message; end
def pbMessage(message); $messages << message; end
def pbBugContestState; raise "contest state should remain uninitialized"; end
require_relative "JohtoDayCare"
require_relative "JohtoBugContestReception"

class JohtoServicesIsolationTest < Minitest::Test
  Desk = Struct.new(:id, :name, :x, :y)
  Avatar = Struct.new(:x, :y, :event) do
    def pbFacingEvent(*); event; end
  end

  def setup
    @legacy = DayCare.new
    $PokemonGlobal = Struct.new(:day_care, :bugContestState).new(@legacy, nil)
    $player = nil
    $messages = []
    $flags = {"ilex_passed" => true, "ilex_authored_tree_cut" => true}
    @desk = Desk.new(7, "Recepção", 3, 4)
    $game_map = Struct.new(:map_id, :events).new(990, {7 => @desk})
    $game_player = Avatar.new(3, 5, @desk)
    @step = EventHandlers.hooks.fetch([:on_player_step_taken, :blue_johto_route34_day_care])
  end

  def test_contest_reception_does_not_create_a_contest_or_start_day_care
    assert_equal 1, EventHandlers.hooks.size
    @step.call
    assert BlueJohtoBugContestReception.ask(990, 7, 3, 4, 3, 5, @desk.name.unpack1("H*"))
    refute $PokemonGlobal.instance_variable_defined?(BlueJohtoDayCare::SAVE_KEY)
    assert_nil $PokemonGlobal.bugContestState
    assert_same @legacy, $PokemonGlobal.day_care
    assert_equal 0, @legacy.steps
  end

  def test_only_regional_facility_ticks_and_only_after_ilex
    regional = BlueJohtoDayCare.facility(true)
    refute_same @legacy, regional
    $flags["ilex_authored_tree_cut"] = false
    @step.call
    assert_equal 0, regional.steps
    $flags["ilex_authored_tree_cut"] = true
    @step.call
    assert_equal 1, regional.steps
    assert_same @legacy, $PokemonGlobal.day_care
    assert_equal 0, @legacy.steps
    assert_nil $PokemonGlobal.bugContestState
  end
end
