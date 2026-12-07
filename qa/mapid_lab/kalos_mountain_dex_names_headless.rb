# Stand-ins for renderer/game instances; only source-pinned Ruby methods
# below are the actual Decades UI. No real windows, credits or saves.
require "json"
require_relative "kalos_mountain_dex_names_plan"

class Game_Temp
  attr_accessor :regional_dexes_data
end
class Phone; end
class DayCare; end
module Settings
  USE_CURRENT_REGION_DEX = false # Asserted from the same stock Settings script.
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

def _INTL(s, *)
  return "QA-locale::#{s}" if $alternate_locale
  s
end
def validate(spec)
  raise "unexpected validation args" unless spec.all? { |value, type| value.is_a?(type) }
end
def load_data(path)
  raise "unexpected engine file reference" unless path == "Data/regional_dexes.dat"
  $qa_table
end
def assert(ok, why)
  raise "detached assertion failed: #{why}" unless ok
end
def refusal
  begin
    yield
  rescue MountainDexMigrationQA::Refused
    return
  end
  raise "unsupported UI table/profile accepted"
end
def pbFadeOutIn
  yield
end

class NativeProfile
  attr_reader :accessible_dexes
  # Counts irrelevant to name mapping; stock list length used separately.
  def seen_count(_dex); 0; end
  def owned_count(_dex); 0; end
end
class NativeGlobal
  attr_accessor :pokedexDex, :pokedexIndex
end
class HeadlessMenuScreen; end
class HeadlessMenuScene
  attr_reader :labels, :metrics, :ended
  def initialize(choices)
    @choices = choices.dup
    @ended = false
  end
  def pbStartScene(labels, metrics)
    @labels, @metrics = labels, metrics
  end
  def pbScene
    raise "native menu asked for unexpected input" if @choices.empty?
    @choices.shift
  end
  def pbEndScene; @ended = true; end
end
class PokemonPokedex_Scene; end
class PokemonPokedexScreen
  def initialize(_scene); end
  def pbStartScreen
    $selections << $PokemonGlobal.pokedexDex
  end
end
class PokemonPokedexInfo_Scene; end
class PokemonPokedexInfoScreen
  def initialize(_scene); end
  def pbStartScreen(_list, index, region)
    $entry_reads << [$PokemonGlobal.pokedexDex, region]
    index
  end
end
class HeadlessEntry
  class Cursor
    attr_accessor :index
    def refresh; end
  end
  def initialize
    @sprites = {"pokedex" => Cursor.new}
    @dexlist = []
    @searchResults = false
  end
  def pbFadeOutAndHide(_sprites); {}; end
  def pbFadeInAndShow(_sprites, _old); end
  def pbRefreshDexList(_cursor); end
  def pbRefresh; end
end

dir = File.realpath(ARGV.fetch(0))
{
  "profile.rb" => NativeProfile, "loader.rb" => Object, "metadata.rb" => NativeGlobal,
  "settings.rb" => Settings, "menu.rb" => HeadlessMenuScreen, "entry.rb" => HeadlessEntry
}.each do |file, klass|
  p = File.join(dir, file)
  klass.class_eval(File.read(p), p, 1)
end
old, current = JSON.parse(File.read(File.join(dir, "tables.json"))).map do |slots|
  slots.map { |slot| slot.map(&:to_sym).freeze }.freeze
end
GameData::Species.entries = current.flatten.uniq.map { |s| GameData::Species::Entry.new(s).freeze }.freeze
legacy_binary = File.binread(File.join(dir, "old.dat"))
append_binary = File.binread(File.join(dir, "new.dat"))
$layout = MountainDexMigrationQA::Layout.bind(legacy_binary, append_binary)
mountain = $layout.old_regional_count
national = $layout.current_regional_count

original_settings = Settings.method(:pokedex_names)
legacy_labels = original_settings.call
legacy_expected = legacy_labels.map { |row| row.is_a?(Array) ? row.dup.freeze : row }
legacy_expected.freeze
assert(legacy_labels.length == mountain + 1 && legacy_labels[-1].is_a?(String), "stock layout width")
module DetachedSettingsFacade
  def pokedex_names
    MountainDexNamesQA.plan(layout: $layout, active_bytes: $qa_bytes, stock_names: super,
                            profile_slots: $player.pokedex.dexes_count) { |label| _INTL(label) }
  end
end
# This prepend belongs to the executable QA harness alone, never to game code.
Settings.singleton_class.prepend(DetachedSettingsFacade)

def activate(table, bytes)
  $qa_table = table
  $qa_bytes = bytes
  $game_temp = nil
end

def profile_fixture
  profile = NativeProfile.new
  global = NativeGlobal.new
  profile.instance_variable_get(:@seen).merge!(ARCEUS: true, CHESPIN: true, DIGLETT: true)
  profile.unlock(29)
  profile.unlock(-1)
  $player = Struct.new(:pokedex).new(profile)
  $PokemonGlobal = global
  [profile, global]
end

def run_menu(choices)
  $selections = []
  display = HeadlessMenuScene.new(choices)
  HeadlessMenuScreen.new(display).pbStartScreen
  assert(display.ended, "menu did not exit")
  display
end

activate(old, legacy_binary)
old_profile, old_global = profile_fixture
labels_before = Settings.pokedex_names
assert(labels_before == legacy_expected && labels_before[-1] == labels_before[mountain], "old Settings changed")
old_menu = run_menu([1, 2, -1])
assert(old_profile.accessible_dexes == [0, 29, -1] && $selections == [29, -1], "old menu unlock/order")
assert(old_menu.labels == [legacy_expected[0][0], legacy_expected[29][0], legacy_expected[-1], "Exit"],
       "old menu words changed")
assert(old_menu.metrics.map(&:last) == [old[0].length, old[29].length, GameData::Species.entries.length],
       "old menu numbers changed")

activate(current, append_binary)
refusal { Settings.pokedex_names } # Active append + old 36-position profile.
new_profile, new_global = profile_fixture
labels_after = Settings.pokedex_names
expected_mountain = "Mountain Kalos Pokédex"
assert(labels_after.length == national + 1 && labels_after.take(mountain) == legacy_expected.take(mountain) &&
       labels_after[mountain] == expected_mountain && labels_after[-1] == labels_after[national] &&
       labels_after[national] == legacy_expected[-1] && labels_after[mountain].is_a?(String),
       "new label table layout or world map behavior differs")
assert(run_menu([2, -1]).labels == old_menu.labels && $selections == [-1] &&
       !new_profile.unlocked?(mountain), "label alone exposed the locked Mountain")

new_profile.unlock(mountain) # fixture only; never performed by candidate.
new_menu = run_menu([1, 2, 3, -1])
assert(new_profile.accessible_dexes == [0, 29, mountain, -1] &&
       $selections == [29, mountain, -1], "Mountain/National selection token changed")
assert(new_menu.labels == [legacy_expected[0][0], legacy_expected[29][0], expected_mountain,
                           legacy_expected[-1], "Exit"] &&
       new_menu.metrics.map(&:last) == [old[0].length, old[29].length, 151, GameData::Species.entries.length],
       "visible labels or native lengths changed")

$entry_reads = []
entry = HeadlessEntry.new
[29, mountain, -1].zip([29, mountain, national]).each do |chosen, cursor_slot|
  new_global.pokedexDex = chosen
  assert(entry.pbGetSavePositionIndex == cursor_slot, "entry view reads wrong absolute index")
  entry.pbDexEntry(9)
  assert(new_global.pokedexIndex[cursor_slot] == 9, "entry cursor slot changed")
end
assert($entry_reads == [[29, legacy_expected[29][1]], [mountain, -1], [-1, -1]],
       "Mountain or National gained a guessed world-map ID")

$alternate_locale = true
translated = Settings.pokedex_names
assert(translated[mountain] == "QA-locale::Mountain Kalos Pokédex" &&
       translated[-1] == "QA-locale::#{legacy_expected[-1]}" &&
       translated[29] == ["QA-locale::#{legacy_expected[29][0]}", legacy_expected[29][1]],
       "translated label or original world-map ID is not preserved")
$alternate_locale = false
assert(original_settings.call == legacy_expected && Settings.pokedex_names == labels_after,
       "stock labels changed or repeated lookup inserted twice")

bad_names = legacy_expected.dup
bad_names[3] = [bad_names[3][0], "town-map-id"]
refusal do
  MountainDexNamesQA.plan(layout: $layout, active_bytes: append_binary, stock_names: bad_names,
                         profile_slots: national + 1) { expected_mountain }
end
refusal do
  MountainDexNamesQA.plan(layout: $layout, active_bytes: append_binary, stock_names: legacy_expected,
                         profile_slots: national + 1) { legacy_expected[-1] }
end
refusal do
  MountainDexNamesQA.plan(layout: $layout, active_bytes: "other table", stock_names: legacy_expected,
                         profile_slots: national + 1) { expected_mountain }
end
assert(original_settings.call == legacy_expected, "refused case modified stock labels")
puts "KALOS_MOUNTAIN_NAMES_MENU_QA_OK old_labels=36 new_labels=37 legacy_regional_preserved=35 " \
     "mountain=35 national_cursor=36 national_selection=-1 mountain_length=151 " \
     "locked_hidden=true profile_mismatch_refused=true town_map_override=false locale_hook=true installed=false"
