# Isolated validation only. Synthetic in-memory profiles and exact native methods.
require "json"
require_relative "kalos_mountain_dex_migration_plan"

class Game_Temp
  attr_accessor :regional_dexes_data
end
class Phone; end
class DayCare; end
module Settings
  # Exact pinned stock constant tested by the Python extractor.
  USE_CURRENT_REGION_DEX = false
end
module GameData
  class Species
    Entry = Struct.new(:species)
    class << self
      attr_accessor :entries
      def each_species(&b); @entries.each(&b); end
    end
  end
end

def _INTL(s, *); s; end
def validate(spec)
  raise "unexpected validation" unless spec.all? { |val, type| val.is_a?(type) }
end
def load_data(path)
  raise "unexpected engine control" unless path == "Data/regional_dexes.dat"
  $qa_table
end

def assert(ok, message)
  raise "fixture failed: #{message}" unless ok
end

def rejects
  begin
    yield
  rescue MountainDexMigrationQA::Refused
    return
  end
  raise "malformed profile/layout was allowed"
end

def use_table(table)
  $qa_table = table
  $game_temp = nil
end

def select_globals(profile, metadata)
  $player = Struct.new(:pokedex).new(profile)
  $PokemonGlobal = metadata
end

class NativeProfile
  # Same trivial reader declared on the stock Player::Pokedex.
  attr_reader :accessible_dexes
end
class NativeGlobal
  attr_accessor :pokedexDex, :pokedexIndex
end
class NativeScene; end

dir = File.realpath(ARGV.fetch(0))
native_files = {
  "profile_methods.rb" => NativeProfile,
  "global_methods.rb" => NativeGlobal,
  "ui_methods.rb" => NativeScene,
  "settings_methods.rb" => Settings,
  "loader.rb" => Object
}
native_files.each do |name, klass|
  full = File.join(dir, name)
  klass.class_eval(File.read(full), full, 1)
end
before, next_table = JSON.parse(File.read(File.join(dir, "tables.json"))).map do |slots|
  slots.map { |slot| slot.map(&:to_sym).freeze }.freeze
end
GameData::Species.entries = next_table.flatten.uniq.map { |s| GameData::Species::Entry.new(s).freeze }.freeze
old_data = File.binread(File.join(dir, "old.dat"))
new_data = File.binread(File.join(dir, "new.dat"))
layout = MountainDexMigrationQA::Layout.bind(old_data, new_data)
mountain = layout.old_regional_count
national_before = mountain
national_after = layout.current_regional_count
bad_layout = new_data.dup
bad_layout.setbyte(-1, bad_layout.getbyte(-1) ^ 1)
rejects { MountainDexMigrationQA::Layout.bind(old_data, bad_layout) }
rejects { MountainDexMigrationQA::Layout.bind(new_data, old_data) }
rejects { MountainDexMigrationQA::Layout.bind(nil, new_data) }

# Baseline and target use the exact real loaders with test-only in-memory arrays.
assert(before.length == mountain && next_table.length == national_after, "table sizes")
use_table(before)
base_profile, base_global = NativeProfile.new, NativeGlobal.new
select_globals(base_profile, base_global)
scene = NativeScene.new
assert(base_profile.dexes_count == mountain + 1 && base_global.pokedexIndex.length == mountain + 1,
       "stock old initialization shape")
base_global.pokedexDex = -1
assert(scene.pbGetPokedexRegion == -1 && scene.pbGetSavePositionIndex == national_before,
       "old selection -1 maps to old National cursor")
legacy_names = Settings.pokedex_names
assert(legacy_names.length == mountain + 1 && legacy_names[mountain] == legacy_names[-1],
       "stock display labels need their own append before National")

cases = 0
[true, false].product([-1, 0, mountain - 1], [0, 77, -1]) do |national, selected, national_cursor|
  use_table(before)
  old_profile, old_global = NativeProfile.new, NativeGlobal.new
  old_profile.unlock(12)
  old_profile.unlock(mountain - 1)
  old_profile.unlock(-1) if national
  old_global.pokedexDex = selected
  old_global.pokedexIndex[1] = 9
  old_global.pokedexIndex[national_before] = national_cursor
  old_flags = old_profile.instance_variable_get(:@unlocked_dexes).dup.freeze
  old_cursor = old_global.pokedexIndex.dup.freeze
  plan = MountainDexMigrationQA.plan(layout: layout, unlocked: old_flags,
                                      cursors: old_cursor, selected: selected)
  assert(plan[:status] == :planned && plan[:selected] == selected, "selected token changed")
  assert(plan[:unlocked].take(mountain) == old_flags.take(mountain) &&
         plan[:cursors].take(mountain) == old_cursor.take(mountain), "legacy regional data changed")
  assert(plan[:unlocked][mountain] == false && plan[:cursors][mountain] == 0 &&
         plan[:unlocked][national_after] == national &&
         plan[:cursors][national_after] == national_cursor, "National data was lost or assigned to Mountain")

  use_table(next_table)
  current, meta = NativeProfile.new, NativeGlobal.new
  # Simulate application only in newly-created QA stand-ins, not in a loaded save.
  current.instance_variable_set(:@unlocked_dexes, plan[:unlocked].dup)
  current.instance_variable_get(:@seen)[:DIGLETT] = true
  current.refresh_accessible_dexes
  meta.pokedexIndex = plan[:cursors].dup
  meta.pokedexDex = plan[:selected]
  select_globals(current, meta)
  actual_index = selected == -1 ? national_after : selected
  assert(scene.pbGetPokedexRegion == selected && scene.pbGetSavePositionIndex == actual_index,
         "selected location altered by native menu methods")
  assert(meta.pokedexIndex[actual_index] == (selected == -1 ? national_cursor : old_cursor[selected]),
         "native UI reads the wrong cursor")
  assert(current.unlocked?(-1) == national && !current.unlocked?(mountain) &&
         current.unlocked?(12) && !current.accessible_dexes.include?(mountain) &&
         current.accessible_dexes.include?(-1) == national, "native unlock/accessibility disagreement")
  again = MountainDexMigrationQA.plan(layout: layout, unlocked: plan[:unlocked],
                                       cursors: plan[:cursors], selected: plan[:selected])
  assert(again == plan.merge(status: :already_current), "migration is not idempotent")
  assert(old_flags == old_profile.instance_variable_get(:@unlocked_dexes) &&
         old_cursor == old_global.pokedexIndex, "legacy fixtures were altered")
  cases += 1
end

use_table(next_table)
fresh, new_global = NativeProfile.new, NativeGlobal.new
assert(fresh.dexes_count == national_after + 1 && new_global.pokedexIndex.length == national_after + 1,
       "stock fresh initialization shape")
fresh.unlock(mountain)
new_global.pokedexDex = mountain
new_global.pokedexIndex[mountain] = 23
fresh_flags = fresh.instance_variable_get(:@unlocked_dexes).dup.freeze
fresh_cursor = new_global.pokedexIndex.dup.freeze
fresh_plan = MountainDexMigrationQA.plan(layout: layout, unlocked: fresh_flags,
                                         cursors: fresh_cursor, selected: mountain)
assert(fresh_plan == {status: :already_current, unlocked: fresh_flags, cursors: fresh_cursor, selected: mountain} &&
       fresh.unlocked?(mountain) && !fresh.unlocked?(-1), "already-eligible new profiles were reset")
select_globals(fresh, new_global)
assert(scene.pbGetSavePositionIndex == mountain, "native current Mountain view uses wrong cursor")

legacy_flags = frozen_flags = base_profile.instance_variable_get(:@unlocked_dexes).dup.freeze
legacy_cursor = base_global.pokedexIndex.dup.freeze
invalid_flag = legacy_flags.dup
invalid_flag[2] = 1
invalid_cursor = legacy_cursor.dup
invalid_cursor[2] = "-1"
wrong_negative = legacy_cursor.dup
wrong_negative[2] = -2
negative_cases = [
  [legacy_flags, fresh_cursor, -1], [fresh_flags, legacy_cursor, 0],
  [invalid_flag, legacy_cursor, 0], [legacy_flags, invalid_cursor, 0],
  [legacy_flags, wrong_negative, 0], [legacy_flags, legacy_cursor, mountain],
  [fresh_flags, fresh_cursor, national_after], [legacy_flags, legacy_cursor, -2],
  [legacy_flags, legacy_cursor, nil], [legacy_flags[0...34], legacy_cursor[0...34], 0],
]
negative_cases.each do |flags, cursors, selected|
  f0 = flags.dup
  c0 = cursors.dup
  rejects do
    MountainDexMigrationQA.plan(layout: layout, unlocked: flags, cursors: cursors, selected: selected)
  end
  assert(flags == f0 && cursors == c0, "malformed input changed")
end
assert(frozen_flags == legacy_flags, "legacy input mutated")
puts "KALOS_MOUNTAIN_PROFILE_MEMORY_QA_OK migrated_cases=#{cases} malformed=#{negative_cases.length} " \
     "legacy_flags=36 current_flags=37 national_selection=-1 cursor_moved=true after_name_table_required=true " \
     "new_idempotent=true actual_locked=true real_profiles=false"
