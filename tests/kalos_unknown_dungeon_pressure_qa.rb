require "minitest/autorun"
require File.expand_path(ARGV.shift)
require_relative "../scripts/regions/KalosUnknownDungeon"

class Pokemon
  attr_accessor :shiny, :super_shiny
  attr_reader :id, :level
  def initialize(id, level)
    @id, @level, @personalID = id, level, 1
  end
  def species_data; GameData::Species.try_get(@id); end
  def form_simple; species_data.form; end
end
module GameData
  module Species
    def self.try_get(id); id == :MEWTWO ? $species : nil; end
  end
  module Ability
    def self.try_get(id); id == :PRESSURE && $pressure ? Object.new : nil; end
  end
end
module BlueKalosLeagueHall
  def self.flags; $flags; end
  def self.archive(local); local.equal?($flags) && $hall ? {champion: :FIXTURE} : nil; end
end
module BlueKalosOpening
  def self.has_partner?; true; end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module WildBattle
  def self.start_core(foe)
    $attempts << [foe, $game_temp.battle_rules.dup]
    $game_temp.battle_rules.clear
    3 # synthetic flee only; never claim capture or mutate party
  end
end
def BlueKalosUnknownDungeon.ready?; true; end
def _INTL(text); text; end
def pbMessage(text); $messages << text; end
def pbConfirmMessage(_text); $confirm; end
def setBattleRule(*args); $game_temp.battle_rules.concat(args); end

class UnknownDungeonPressureTest < Minitest::Test
  B = BlueKalosUnknownDungeon
  Species = Struct.new(:form, :abilities, :hidden_abilities)
  def setup
    $pressure, $hall, $confirm = true, false, true
    $species = Species.new(0, [:INTIMIDATE], [:UNNERVE, :NEUROFORCE, :PRESSURE, :PSYCHICSURGE, :LEVITATE])
    $flags, $attempts, $messages = {}, [], []
    $game_temp = Struct.new(:battle_rules).new([])
  end

  def test_actual_decades_pressure_resolves_by_existing_hidden_index
    assert_nil $species.abilities.index(:PRESSURE), "original resolver could not prepare this asset"
    mon = B.foe
    assert_equal [:MEWTWO, 70, 0, :PRESSURE, 4, false, false],
                 [mon.id, mon.level, mon.form_simple, mon.ability_id, mon.ability_index, mon.shiny, mon.super_shiny]
    assert_equal [:INTIMIDATE], $species.abilities
    assert_equal 3, $species.hidden_abilities.index(:PRESSURE) + 1
  end

  def test_preserves_canonical_normal_index_over_hidden_copy
    $species.abilities = [:INTIMIDATE, :PRESSURE]
    mon = B.foe
    assert_equal [1, :PRESSURE], [mon.ability_index, mon.ability_id]
    $species.abilities = [:PRESSURE]
    assert_equal 0, B.foe.ability_index
  end

  def test_rejects_unavailable_or_out_of_range_definition
    $species.abilities = [:INTIMIDATE, :UNNERVE, :PRESSURE]
    $species.hidden_abilities = [:UNNERVE]
    assert_nil B.foe
    $species.hidden_abilities = [:PRESSURE]
    $pressure = false
    assert_nil B.foe
    $pressure = true
    $species.form = 1
    assert_nil B.foe
  end

  def test_native_hall_dialog_and_flee_do_not_write_a_capture
    B.interact
    assert_empty $attempts
    refute $flags.key?(B::RECEIPT)
    $hall, $confirm = true, false
    refute B.interact
    assert_empty $attempts
    $confirm = true
    refute B.interact
    assert_equal 1, $attempts.length
    foe, rules = $attempts.first
    assert_equal [70, :PRESSURE], [foe.level, foe.ability_id]
    assert_equal ["single", "nopartner", "canRun", "canLose", "outcome", -1], rules
    refute $flags.key?(B::RECEIPT)
  end
end
