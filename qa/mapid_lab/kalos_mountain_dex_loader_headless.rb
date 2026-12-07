# Synthetic memory only. Stock loader/registry run exactly; map and display
# calls stop at in-memory assertions, not the graphical RPG Maker engine.
require "json"
require_relative "kalos_mountain_dex_loader_preflight"
require_relative "kalos_mountain_dex_names_plan"

class Player
  attr_reader :pokedex, :party
  def initialize
    @pokedex = Pokedex.new
    @party = [:UNCHANGED_FIXTURE].freeze
  end
  class Pokedex
    attr_reader :accessible_dexes
  end
end
class PokemonGlobalMetadata
  attr_accessor :pokedexDex, :pokedexIndex
end
class Game_Temp
  attr_accessor :regional_dexes_data, :last_uptime_refreshed_play_time
end
class GameStats
  attr_accessor :play_sessions
  def initialize; @play_sessions = 7; end
end
class Phone; end
class DayCare; end
class PokemonMapMetadata
  def updateMap; $events << :metadata_update; end
end
class Scene_Map
  def initialize; $events << :scene_created; end
end
module System
  def self.uptime; 42; end
end
module Graphics
  class << self
    attr_accessor :frame_count
  end
end
module Settings
  USE_CURRENT_REGION_DEX = false # checked in pinned source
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
%w[Game_System PokemonSystem Game_Switches Game_Variables Game_SelfSwitches
   Game_Screen PokemonMapFactory Game_Player PokemonBag PokemonStorage].each do |name|
  Object.const_set(name, Class.new)
end

def _INTL(s, *); s; end
def validate(spec)
  raise "unexpected synthetic validation argument" unless spec.all? { |v, t| v.is_a?(t) }
end
def load_data(path)
  raise "no file loading permitted" unless path == "Data/regional_dexes.dat" && $game_temp.regional_dexes_data
  raise "test should use the prevalidated in-memory cache"
end
def assert(ok, why)
  raise "synthetic loader assertion failed: #{why}" unless ok
end

def pbAutoplayOnSave
  $events << :autoplay
end

module Game
  def self.load_map
    # First possible UI exposure after the actual Game.load stock callbacks.
    $events << :first_label_access
    assert($player.equal?($expected_prepared[:player]) &&
           $PokemonGlobal.equal?($expected_prepared[:global_metadata]), "stock globals were not adapted first")
    assert($PokemonGlobal.pokedexDex == -1 && $PokemonGlobal.pokedexIndex[36] == 31 &&
           $PokemonGlobal.pokedexIndex[35] == 0 && $player.pokedex.unlocked?(-1) &&
           !$player.pokedex.unlocked?(35) && !$player.pokedex.accessible_dexes.include?(35),
           "legacy National state exposed Mountain during first UI access")
    words = Settings.pokedex_names
    assert(words[35] == "Mountain Kalos Pokédex" && words[36] == words[-1], "wrong first label mapping")
    $game_map = Object.new
    def $game_map.update
      $events << :map_update
    end
  end
end

dir = File.realpath(ARGV.fetch(0))
{
  "pokedex.rb" => Player::Pokedex, "regional.rb" => Object,
  "metadata.rb" => PokemonGlobalMetadata, "settings.rb" => Settings, "StartGame.rb" => Game,
  "SaveData_Value.rb" => Object, "Game_SaveValues.rb" => Object
}.each do |file, klass|
  file_path = File.join(dir, file)
  klass.class_eval(File.read(file_path), file_path, 1)
end
module ObserveValueLoad
  def load(value)
    $events << [:stock_value, id]
    super
  end
end
SaveData::Value.prepend(ObserveValueLoad)
module LabelsInMemoryOnly
  def pokedex_names
    MountainDexNamesQA.plan(layout: $layout, active_bytes: $active_binary, stock_names: super,
                            profile_slots: $player.pokedex.dexes_count) { |key| _INTL(key) }
  end
end
Settings.singleton_class.prepend(LabelsInMemoryOnly)
old, candidate = JSON.parse(File.read(File.join(dir, "tables.json"))).map do |slots|
  slots.map { |list| list.map(&:to_sym).freeze }.freeze
end
GameData::Species.entries = candidate.flatten.uniq.map { |s| GameData::Species::Entry.new(s).freeze }.freeze
$layout = MountainDexMigrationQA::Layout.bind(File.binread(File.join(dir, "old.dat")),
                                             File.binread(File.join(dir, "new.dat")))
$active_binary = File.binread(File.join(dir, "new.dat"))
$game_temp = Game_Temp.new
$game_temp.regional_dexes_data = old
legacy, global_meta = Player.new, PokemonGlobalMetadata.new
legacy.pokedex.instance_variable_get(:@seen)[:DIGLETT] = true
legacy.pokedex.unlock(-1)
global_meta.pokedexDex = -1
global_meta.pokedexIndex[35] = 31
source = {
  player: legacy, frame_count: 98, game_system: Game_System.new, pokemon_system: PokemonSystem.new,
  switches: Game_Switches.new, variables: Game_Variables.new, self_switches: Game_SelfSwitches.new,
  game_screen: Game_Screen.new, map_factory: PokemonMapFactory.new, game_player: Game_Player.new,
  global_metadata: global_meta, map_metadata: PokemonMapMetadata.new, bag: PokemonBag.new,
  storage_system: PokemonStorage.new, essentials_version: "21.1", game_version: "QA", stats: GameStats.new
}.freeze
registry = SaveData.instance_variable_get(:@values)
assert(registry.map(&:id) == source.keys, "synthetic hash does not cover exact real stock registrations")
$events = []
SaveData.load_bootup_values(source)
boot = [:game_system, :pokemon_system, :essentials_version, :game_version, :stats]
assert($events == boot.map { |id| [:stock_value, id] }, "stock boot order changed")
$events.clear
$player, $PokemonGlobal, $scene = Object.new, Object.new, Object.new
untouched = [$player, $PokemonGlobal, $scene]
$game_temp.regional_dexes_data = candidate
inactive_labels = false
begin
  MountainDexNamesQA.plan(layout: $layout, active_bytes: $active_binary,
                         stock_names: Array.new(36), profile_slots: legacy.pokedex.dexes_count)
rescue MountainDexMigrationQA::Refused
  inactive_labels = true
end
assert(inactive_labels, "old shape was eligible for the detached new view")

def try_prep(save, table, registry)
  MountainDexLoaderQA.prepare(
    save: save, layout: $layout, active_bytes: $active_binary,
    cached_table: $game_temp.regional_dexes_data, verified_table: table,
    registration: registry
  )
end

def rejected(save, table, registry, untouched, legacy, global_meta)
  snapshot = [legacy.pokedex.instance_variable_get(:@unlocked_dexes).dup,
              global_meta.pokedexIndex.dup, global_meta.pokedexDex,
              registry.map(&:loaded?), $game_temp.regional_dexes_data,
              $stats.play_sessions]
  begin
    try_prep(save, table, registry)
  rescue MountainDexMigrationQA::Refused
    after = [legacy.pokedex.instance_variable_get(:@unlocked_dexes),
             global_meta.pokedexIndex, global_meta.pokedexDex,
             registry.map(&:loaded?), $game_temp.regional_dexes_data,
             $stats.play_sessions]
    assert(snapshot == after && $events.empty? && [$player, $PokemonGlobal, $scene] == untouched,
           "rejected request mutated source or started stock loader")
    return
  end
  raise "malformed session was allowed"
end

broken = global_meta.dup
broken.pokedexIndex = [0]
bad_select = global_meta.dup
bad_select.pokedexDex = 35
bad_seen = legacy.dup
bad_dex = legacy.pokedex.dup
bad_dex.instance_variable_set(:@seen, nil)
bad_seen.instance_variable_set(:@pokedex, bad_dex)
[
  source.merge(global_metadata: broken), source.merge(global_metadata: bad_select),
  source.merge(player: bad_seen), source.merge(map_metadata: Object.new)
].each { |bad| rejected(bad, candidate, registry, untouched, legacy, global_meta) }
rejected(source, old, registry, untouched, legacy, global_meta)

# Force an already-loaded selected registration with the real stock Value#load,
# then simulate the stale-session case without undoing its state inside preflight.
player_value = registry.find { |item| item.id == :player }
player_value.load(legacy)
$events.clear
$player = untouched[0]
rejected(source, candidate, registry, untouched, legacy, global_meta)
player_value.mark_as_unloaded

$expected_prepared = try_prep(source, candidate, registry)
assert($events.empty? && [$player, $PokemonGlobal, $scene] == untouched &&
       !$expected_prepared[:player].equal?(legacy) && !$expected_prepared[:global_metadata].equal?(global_meta) &&
       $expected_prepared[:player].party.equal?(legacy.party) && $expected_prepared[:bag].equal?(source[:bag]),
       "accepted plan touched native globals or unrelated data before loading")
assert(legacy.pokedex.dexes_count == 36 && legacy.pokedex.unlocked?(35) &&
       global_meta.pokedexIndex.length == 36 && global_meta.pokedexIndex[35] == 31,
       "legacy source was mutated")
Game.load($expected_prepared)
remaining = source.keys - boot
expected = remaining.map { |id| [:stock_value, id] } +
           [:first_label_access, :autoplay, :map_update, :metadata_update, :scene_created]
assert($events == expected && $stats.play_sessions == 8 &&
       $game_temp.last_uptime_refreshed_play_time == 42, "stock Continue ordering changed")
assert(legacy.pokedex.dexes_count == 36 && global_meta.pokedexIndex[35] == 31, "source changed after load")
puts "KALOS_MOUNTAIN_LOADER_MEMORY_QA_OK boot_values=#{boot.length} continued_values=#{remaining.length} " \
     "adapted_before_stock=true first_labels_after_both_globals=true mountain_locked=true " \
     "national_cursor_preserved=true rejected_unchanged=6 no_save_file=true installed=false"
