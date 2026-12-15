# frozen_string_literal: true
require "minitest/autorun"
require_relative "paldea_habitat_runtime"

Tag = Struct.new(:id_number, :land_wild_encounters, :shows_grass_rustle, :shows_tall_grass_rustle,
                 :deep_bush, :can_surf, :ice, :ledge, :can_surf_freely)
LandTag = Tag.new(44, true, false, false, false, false, false, false, false)
WaterTag = Tag.new(7, false, false, false, false, true, false, false, true)
module GameData
  class Species
    def self.exists?(id)
      %i[LECHONK PSYDUCK MAGIKARP MURKROW].include?(id)
    end
  end
  class TerrainTag
    def self.get(id)
      raise "unexpected terrain" unless id == 44
      LandTag
    end
  end
end
MapFixture = Struct.new(:map_id, :width, :height) do
  def terrain_tag(x, _y)
    x == 2 ? WaterTag : LandTag
  end
end
GlobalFixture = Struct.new(:surfing, :forced_movement?)
class PokemonEncounters
  def initialize
    @encounter_tables = { Land: [[1, :PIDGEY, 2, 2]] }
    @step_chances = { Land: 99 }
  end

  def encounter_possible_here?
    true
  end

  def encounter_type
    :Land
  end

  def encounter_triggered?(kind, repel = false, _step = true)
    !repel && @step_chances[kind] == 17
  end

  def choose_wild_pokemon(kind, rolls = 1)
    row = @encounter_tables.fetch(kind).first
    raise "fixture error" if rolls < 1
    row[1..]
  end
end

class PaldeaHabitatRuntimeTest < Minitest::Test
  def setup
    @encounters = PokemonEncounters.new
    $game_map = MapFixture.new(8012, 4, 1)
    $game_player = Struct.new(:x, :y).new(0, 0)
    $PokemonGlobal = GlobalFixture.new(false, false)
    $fixture_edition = :scarlet
    $fixture_daypart = :day
    $fixture_postgame = false
  end

  def test_same_map_has_different_land_and_water_pools
    assert @encounters.encounter_possible_here?
    assert_equal :LECHONK, @encounters.choose_wild_pokemon(:Land).first
    assert @encounters.encounter_triggered?(:Land)
    refute @encounters.encounter_triggered?(:Land, true)
    $game_player.x = 1
    assert_equal :PSYDUCK, @encounters.choose_wild_pokemon(:Land).first
    $game_player.x = 2
    refute @encounters.encounter_possible_here?
    $PokemonGlobal.surfing = true
    assert_equal :Water, @encounters.encounter_type
    assert_equal :MAGIKARP, @encounters.choose_wild_pokemon(:Water).first
    assert_nil @encounters.choose_wild_pokemon(:Land)
  end

  def test_late_levels_follow_only_the_local_earned_ending
    assert_equal [:LECHONK, 5, 7], @encounters.choose_wild_pokemon(:Land)
    $fixture_postgame = true
    assert_equal [:LECHONK, 60, 63], @encounters.choose_wild_pokemon(:Land)
    $game_player.x = 1
    assert_equal [:PSYDUCK, 5, 7], @encounters.choose_wild_pokemon(:Land)
  end

  def test_edition_time_safe_cells_and_foreign_maps
    $fixture_edition = :violet
    $fixture_daypart = :night
    assert_equal :MURKROW, @encounters.choose_wild_pokemon(:Land).first
    $fixture_daypart = :day
    assert_equal :LECHONK, @encounters.choose_wild_pokemon(:Land).first
    $game_player.x = 3
    assert_nil @encounters.encounter_type
    refute @encounters.encounter_triggered?(:Land)
    $game_player.x = 0
    $PokemonGlobal[1] = true
    refute @encounters.encounter_possible_here?
    $PokemonGlobal[1] = false
    assert_raises(RuntimeError) { @encounters.choose_wild_pokemon(:Land, 0) }
    $game_map.map_id = 5112
    assert_equal :PIDGEY, @encounters.choose_wild_pokemon(:Land).first
    refute @encounters.encounter_triggered?(:Land)
  end
end

def test_pool(species)
  BluePaldeaHabitat::EDITIONS.to_h do |edition|
    [edition, BluePaldeaHabitat::SEASONS.to_h do |period|
      pick = species == "LECHONK" && edition == "violet" && period == "night" ? "MURKROW" : species
      [period, [[100, pick, 5, 7]]]
    end]
  end
end
digest = Digest::SHA256.hexdigest("signed map fixture")
habitats = %w[LECHONK PSYDUCK MAGIKARP].each_with_index.map do |species, x|
  { "method" => (x == 2 ? "water" : "land"), "cells" => [[x, 0]], "step_chance" => 17,
    "pools" => test_pool(species) }
end
late = test_pool("LECHONK")
late.each_value { |pools| pools.each_value { |rows| rows.each { |row| row[2], row[3] = 60, 63 } } }
habitats[0]["postgame_pools"] = late
plan = { "format" => 1, "maps" => [{ "map_id" => 8012, "shape" => [4, 1], "map_sha256" => digest,
                                     "reserved" => [[3, 0]], "habitats" => habitats }] }
args = { terrain_number: 44, edition: -> { $fixture_edition }, daypart: -> { $fixture_daypart }, postgame: -> { $fixture_postgame } }
begin
  BluePaldeaHabitat.bind!(plan, **args, map_digest: ->(_mid) { "0" * 64 })
  raise "Unexpected map accepted"
rescue ArgumentError => e
  raise unless e.message == "Unexpected Paldea map bytes"
end
BluePaldeaHabitat.bind!(plan, **args, map_digest: ->(_mid) { digest })
