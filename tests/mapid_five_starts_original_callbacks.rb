# Diagnostic mocks only. The renderer, maps and SaveData do not exist here.
require "json"
module BlueRegionStart; end # Host boundary: do not run the native start wrapper.
module EventHandlers
  def self.add(*_args); end # Never install or run global events in this fixture.
end
ARGV.first(4).each { |path| require path }

class FixturePlayer
  attr_reader :party
  def initialize
    @party = []
  end
  def party_full?; @party.size >= 6; end
  def able_pokemon_count; @party.size; end
  def heal_party; end
end

class Pokemon
  attr_reader :species, :level
  def initialize(species, level)
    @species, @level = species, level
  end
end

module GameData
  module Species
    def self.get(mon); Struct.new(:name).new(mon.to_s); end
  end
end

module WildBattle
  def self.start(*args)
    raise "Wrong source-authored Hoenn battle" unless args == [:ZIGZAGOON, 2]
    $wild_calls += 1
    $wild_win
  end
end

def _INTL(text, *_args); text; end
def pbMessage(*_args); true; end
def pbConfirmMessage(*_args); $confirm; end
def setBattleRule(*_args); end
def pbAddPokemonSilent(species, level); pbAddToPartySilent(Pokemon.new(species, level)); end
def pbAddToPartySilent(mon)
  return false unless $successful_add
  $player.party << mon
  true
end

def check(v, msg); raise msg unless v; end
def context(region, map)
  $PokemonGlobal = Struct.new(:blue_regions).new({"version"=>1, "initial"=>region, "current"=>region,
                                                "achievements"=>{}, "leagues"=>[]})
  $player = FixturePlayer.new
  $bag = {}.freeze  # Catch any direct mutation; this fixture has no engine Bag or save.
  $game_map = Struct.new(:map_id, :events).new(map,{})
  $confirm = $successful_add = $wild_win = true
  $wild_calls = 0
end

def unique_party(species)
  check($player.party.map { |mon| [mon.species, mon.level] } == [[species, 5]], "wrong fresh party")
  check($bag.empty? && $PokemonGlobal.blue_regions["achievements"].empty?, "bag or badges changed")
end

# Verified registry roles (inputs from branch, not invented positional or legacy aliases).
johto, hoenn, sinnoh = ARGV[4..6].map { |path| JSON.parse(File.binread(path)) }
check([johto, hoenn, sinnoh].all? { |receipt| receipt["legacy_aliases"] == [] }, "legacy alias appeared")
check(johto["maps"].find { |row| row["source_id"] == 79 }["id"] == 1002, "wrong New Bark")
check(johto["maps"].none? { |row| row["title"].include?("Elm") }, "Elm role now exists; revisit mounting evidence")
check(hoenn["maps"].find { |row| row["source_id"] == 101 }["id"] == 2001, "wrong Route101")
check(hoenn["maps"].find { |row| row["source_id"] == 8 }["id"] == 2004, "wrong Hoenn home")
check(sinnoh["maps"].find { |row| row["symbol"] == "SINNOH_LAKE_VERITY" }["mapid"] == 3005, "wrong Verity")

BlueJohtoPilot::STARTERS.each do |mon|
  context("JOHTO", 1002)
  check(!BlueJohtoPilot.choose_starter_from_ball(mon), "starter before Elm")
  # These direct calls deliberately demonstrate source behavior, not an Elm
  # actor on map1002. Map1002 does NOT have this assembly or any proven doorway.
  check(BlueJohtoPilot.elm, "Elm source dialogue")
  $confirm = false
  check(!BlueJohtoPilot.choose_starter_from_ball(mon) && $player.party.empty?, "cancel mutated Johto")
  $confirm, $successful_add = true, false
  check(!BlueJohtoPilot.choose_starter_from_ball(mon) && $player.party.empty?, "failed Johto grant")
  $successful_add = true
  check(BlueJohtoPilot.choose_starter_from_ball(mon), "Johto source grant")
  check(!BlueJohtoPilot.choose_starter_from_ball(mon), "Johto replay")
  unique_party(mon)
end

BlueHoennPilot::STARTERS.each do |mon|
  context("HOENN", 2000)
  # Inject only a ledger-verified role into the original metadata reader's
  # fixture cache. Its production parser still rejects the four-digit block.
  BlueHoennPilot.instance_variable_set(:@metadata, [nil,{101=>2001}])
  check(!BlueHoennPilot.route_birch, "Birch rescue in Littleroot")
  $game_map.map_id = 701  # old numeric input is not a Route 101 alias
  check(!BlueHoennPilot.route_birch, "legacy id accepted")
  $game_map.map_id = 2001
  check(!BlueHoennPilot.choose_birch_ball(mon), "ball before rescue")
  check(BlueHoennPilot.route_birch, "Birch rescue source")
  $confirm = false
  check(!BlueHoennPilot.choose_birch_ball(mon) && $player.party.empty?, "cancel mutated Hoenn")
  $confirm, $successful_add = true, false
  check(!BlueHoennPilot.choose_birch_ball(mon) && $player.party.empty?, "failed Hoenn grant")
  $successful_add, $wild_win = true, false
  check(!BlueHoennPilot.choose_birch_ball(mon), "loss incorrectly completed rescue")
  unique_party(mon)
  $wild_win = true
  check(BlueHoennPilot.route_birch && $wild_calls == 2, "retry should win without a new starter")
  check(!BlueHoennPilot.choose_birch_ball(mon), "Hoenn replay")
  unique_party(mon)
end

BlueSinnohPilot::STARTERS.each do |mon|
  context("SINNOH", 3005)
  check(!BlueSinnohPilot.choose_starter_from_ball(mon), "starter before Rowan")
  check(BlueSinnohPilot.mother && BlueSinnohPilot.barry_intro && BlueSinnohPilot.rowan_briefcase, "Sinnoh source intro order")
  check(BlueSinnohStarterContracts.preview($PokemonGlobal.blue_regions, mon.to_s) == :native_event_missing,
        "Sinnoh unexpectedly has an accepted physical event")
  check(!BlueSinnohStarterContracts.native_event_ready?($PokemonGlobal.blue_regions, mon.to_s, "3005"),
        "map id alone is not a physical event")
  $successful_add = false
  check(!BlueSinnohPilot.choose_starter_from_ball(mon) && $player.party.empty?, "failed Sinnoh grant")
  $successful_add = true
  # Sinnoh source-level ball handler does not hold a separate confirm menu.
  check(BlueSinnohPilot.choose_starter_from_ball(mon), "Sinnoh source grant")
  check(!BlueSinnohPilot.choose_starter_from_ball(mon), "Sinnoh replay")
  unique_party(mon)
end

puts "MAPID_FIVE_STARTS_SOURCE_CALLBACKS_ONLY regions=3 species=9 old_id_aliases=0 native_grants=0 saves=0"
