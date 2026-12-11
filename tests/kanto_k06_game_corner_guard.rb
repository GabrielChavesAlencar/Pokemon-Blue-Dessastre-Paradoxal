require_relative "../scripts/regions/KantoK06GameCorner"
require "minitest/autorun"

module BlueKantoPilot
  class << self
    attr_accessor :active, :ids, :state, :result, :calls, :record
  end

  def self.kanto_current?
    active
  end

  def self.kanto_map_id(source)
    ids[source]
  end

  def self.progress
    state
  end

  def self.battle(type, name, key)
    calls << [type, name, key]
    state["pilot_wins"] << key if result && record
    result
  end
end

class CornerGuardContract < Minitest::Test
  def setup
    BlueKantoPilot.active = true
    BlueKantoPilot.ids = { 129 => 902, 131 => 903 } # synthetic, never allocated
    BlueKantoPilot.state = { "pilot_wins" => ["Grunt", "KANTO_053_006"] }
    BlueKantoPilot.result = false
    BlueKantoPilot.record = true
    BlueKantoPilot.calls = []
    $PokemonGlobal = Object.new
    @guard = Object.new
    @poster = Object.new
    $game_map = Struct.new(:map_id, :events).new(902, { 54 => @guard, 52 => @poster })
  end

  def test_losing_does_not_unlock_and_win_survives_reopen
    refute BlueKantoGameCorner.poster_open?(@poster)
    refute BlueKantoGameCorner.challenge(@guard)
    refute BlueKantoGameCorner.poster_open?(@poster)
    BlueKantoPilot.result = true
    assert BlueKantoGameCorner.challenge(@guard)
    assert_equal [[:BLUE_KANTO_ROCKET, "Game Corner Guard", BlueKantoGameCorner::GUARD_KEY]] * 2,
                 BlueKantoPilot.calls
    BlueKantoPilot.state = Marshal.load(Marshal.dump(BlueKantoPilot.state))
    assert BlueKantoGameCorner.poster_open?(@poster)
    assert BlueKantoGameCorner.challenge(@guard)
    assert_equal 2, BlueKantoPilot.calls.length
    assert_equal 1, BlueKantoPilot.state["pilot_wins"].count(BlueKantoGameCorner::GUARD_KEY)
  end

  def test_no_access_from_wrong_map_region_or_event
    refute BlueKantoGameCorner.challenge(@poster)
    refute BlueKantoGameCorner.challenge(Object.new)
    BlueKantoPilot.active = false
    refute BlueKantoGameCorner.challenge(@guard)
    BlueKantoPilot.active = true
    $game_map.map_id = 904
    refute BlueKantoGameCorner.challenge(@guard)
    assert_empty BlueKantoPilot.calls
  end

  def test_no_transfer_without_distinct_entry_and_exact_persisted_win
    BlueKantoPilot.result = true
    BlueKantoPilot.record = false
    refute BlueKantoGameCorner.challenge(@guard)
    refute BlueKantoGameCorner.poster_open?(@poster)
    BlueKantoPilot.record = true
    assert BlueKantoGameCorner.challenge(@guard)
    refute BlueKantoGameCorner.poster_open?(@guard)
    BlueKantoPilot.ids[131] = 902
    refute BlueKantoGameCorner.poster_open?(@poster)
    BlueKantoPilot.ids.delete(131)
    refute BlueKantoGameCorner.poster_open?(@poster)
  end
end
