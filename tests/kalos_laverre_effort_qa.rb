# frozen_string_literal: true
require "json"
require "minitest/autorun"
require_relative "../scripts/regions/KalosLaverreServices"
pin = JSON.parse(File.read(ARGV.shift, encoding: "utf-8"))
raise "wrong Laverre Club identity" unless pin.fetch("maps").select { |r| r["id"] == 5075 }
                                              .map { |r| r["symbol"] } == ["LAVERRE_CLUBE"]
module GameData
  module ClassMethodsSymbols
    def register(row); self::DATA[row[:id]] = new(row); end
    def each(&block); self::DATA.each_value(&block); end
  end
  module InstanceMethods; end
  module Ribbon
    def self.try_get(id); Object.new if id == :EFFORT && $ribbon_enabled; end
  end
end
module BlueKalosLaverreTrail
  def self.flags; $progress; end
end
def BlueKalosLaverreServices.ready?; true; end
def _INTL(text, *); text; end
def pbMessage(text); $dialogue << text; end
load ARGV.shift  # Native Stat class + each_main; only the registry substrate is a fixture.
pokemon = File.read(ARGV.shift, encoding: "utf-8")
rules = pokemon.lines.grep(/^  EV_(?:STAT_)?LIMIT\s*=\s*[0-9]+$/)
raise "native EV caps not found" unless rules.length == 2
class Pokemon; end
Pokemon.class_eval(rules.join, "verified native EV constants")
class EffortAwardTest < Minitest::Test
  H = BlueKalosLaverreServices
  Event = Struct.new(:id, :map_id, :name, :x, :y)
  Board = Struct.new(:map_id, :events)
  Actor = Struct.new(:fan) do
    def pbFacingEvent(ignore); raise unless ignore; fan; end
  end
  P = Struct.new(:party)
  Mon = Struct.new(:ev, :ribbons) do
    def egg?; false; end
    def name; "Gengar"; end
    def hasRibbon?(id); ribbons.include?(id); end
    def giveRibbon(id); ribbons << id; end
  end
  def setup
    @fan = Event.new(3201, 5075, "KALOS_LAVERRE_EFFORT", 7, 4)
    $game_map = Board.new(5075, {3201 => @fan})
    $game_player = Actor.new(@fan)
    @mon = Mon.new({HP: Pokemon::EV_STAT_LIMIT, ATTACK: Pokemon::EV_STAT_LIMIT,
                    SPEED: Pokemon::EV_LIMIT - 2 * Pokemon::EV_STAT_LIMIT}, [])
    $player = P.new([@mon])
    $progress = {}
    $ribbon_enabled = true
    $dialogue = []
  end
  def test_achieving_real_total_grants_native_ribbon_once
    assert H.effort_ribbon
    assert_equal [:EFFORT], @mon.ribbons
    refute H.effort_ribbon
  end
  def test_valid_total_below_cap_does_not_grant
    @mon.ev[:SPEED] -= 1
    refute H.effort_ribbon
    assert_empty @mon.ribbons
  end
  def test_over_total_legal_single_stats_does_not_grant
    @mon.ev[:SPEED] += 1
    refute H.effort_ribbon
    assert_empty @mon.ribbons
  end
  def test_exact_total_with_one_out_of_range_stat_does_not_grant
    @mon.ev[:HP] += 1
    @mon.ev[:ATTACK] -= 1
    refute H.effort_ribbon
    assert_empty @mon.ribbons
  end
  def test_malformed_or_non_native_stats_are_not_coerced
    @mon.ev[:HP] = "#{Pokemon::EV_STAT_LIMIT}junk"
    refute H.effort_ribbon
    @mon.ev[:HP] = Pokemon::EV_STAT_LIMIT.to_f
    refute H.effort_ribbon
    @mon.ev[:HP] = Pokemon::EV_STAT_LIMIT
    @mon.ev[:ACCURACY] = 0
    refute H.effort_ribbon
    assert_empty @mon.ribbons
  end
  def test_correct_lead_in_wrong_room_or_missing_ribbon_cannot_earn_it
    $game_map.map_id = @fan.map_id = 5074
    refute H.effort_ribbon
    $game_map.map_id = @fan.map_id = 5075
    $ribbon_enabled = false
    refute H.effort_ribbon
    assert_empty @mon.ribbons
  end
end
