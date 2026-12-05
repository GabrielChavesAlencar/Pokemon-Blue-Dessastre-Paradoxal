# Exercise native hook shape using the exact generated 182-ID MapID gate.
# Synthetic files, party and PC only: this is not a Game.exe timing test.
require "fileutils"
require "json"
require "tmpdir"

baseline = ARGV.delete("--baseline")
root, region_start, registry = ARGV.map { |path| File.expand_path(path) }
files = {
  :music => "scripts/music/BlueMusic.rb",
  :travel => "scripts/battle_polish/RegionTravel.rb",
  :policy => "scripts/battle_polish/RegionalPolicy.rb"
}
module Compiler
  def self.main; end
end

load region_start
files.each_value { |path| load File.join(root, path) }

def check(ok, why)
  raise "Kanto route regression: #{why}" unless ok
end

def pbRgssExists?(path)
  $rgss_file_checks += 1
  File.file?(path)
end

module RPG
  AudioFile = Struct.new(:name, :volume, :pitch)
end

# Model the entry points only. Audio lookup, registration gates and deposit
# logic use the real code above, not replacement implementations.
class MapFixture
  attr_reader :map_id, :map
  def setup(id)
    @map_id = id
    @map = Struct.new(:autoplay_bgm, :bgm).new(true, RPG::AudioFile.new("Native", 75, 100))
    :set_up
  end
  def autoplay
    @map.bgm.name
  end
  def autoplayAsCue
    @map.bgm.name
  end
end
MapFixture.prepend(BlueMusic::MapAudio)

module BlueRegions
  def self.active?
    $story_active
  end
  def self.known?(region)
    %w[KANTO DECADES].include?(region)
  end
  def self.snapshot
    Marshal.load(Marshal.dump($PokemonGlobal.blue_regions))
  end
  def self.allow_specials?(_state, _region, _badges)
    false
  end
end

class BoxFixture
  def initialize
    @slots = {}
  end
  def maxBoxes; 1; end
  def maxPokemon(_box); 30; end
  def [](box, slot); @slots[[box, slot]]; end
  def []=(box, slot, pokemon); @slots[[box, slot]] = pokemon; end
end

PokemonFixture = Struct.new(:species_data) do
  def egg?; false; end
  def fainted?; false; end
end

def measure
  $rgss_file_checks = 0
  outcome = yield
  [outcome, $rgss_file_checks]
end

registry = JSON.parse(File.read(registry))
maps = registry.fetch("maps").values.concat(registry.fetch("supplements").fetch("k06_celadon_services").fetch("maps").values)
ids = maps.to_h { |row| [row.fetch("source_id").to_s, row.fetch("candidate_id")] }
pallet = ids.fetch("7")
routes = ids.values.reject { |id| id == pallet }.first(2)
other = ids.values.reject { |id| ([pallet] + routes).include?(id) }.last
check(ids.size == 182 && ids.values.uniq.size == 182, "expected exact 182 test IDs")
required = %w[Data/MapInfos.rxdata Data/Tilesets.rxdata PBS/encounters_kanto.txt PBS/trainers_kanto.txt
  PBS/trainer_types_kanto.txt PBS/map_metadata_kanto.txt PBS/map_connections_kanto.txt
  Data/blue-kanto-locale.dat Data/blue-kanto-npc-dialogues.dat Data/blue-kanto-pewter-route3-gate.txt
  Data/blue-kanto-pewter-mom-sprite.txt Data/blue-kanto-viridian-route2-line.txt
  Data/blue-kanto-silph-floors.txt] + ["Plugins/ZZZZZ Blue Kanto Pilot/KantoPilot.rb"]

Dir.mktmpdir("kanto-mapid-route") do |path|
  Dir.chdir(path) do
    required.each do |relative|
      FileUtils.mkdir_p(File.dirname(relative))
      File.write(relative, "")
    end
    ids.values.each { |id| File.write(format("Data/Map%03d.rxdata", id), "fixture") }
    File.write("Data/blue-kanto-start.txt", "BLUE_KANTO_START_V1,KANTO,#{pallet},2,3")
    File.write("Data/blue-kanto-ready.txt", "BLUE_KANTO_READY_V1,182,#{pallet}")
    File.write("Data/blue-kanto-install.json", JSON.generate(
      schema: 1, source: "Essentials FRLG 21.1", maps: ids, lab_only: true,
      mapid_runtime: "BlueMapIDLabWindows-v1", content_stage: "K06_CELADON_SERVICES_CI"))
    FileUtils.mkdir_p("Audio/BGM/Kanto")
    soundtrack = ["BLUE_KANTO_MUSIC_V1\tKANTO\t#{'0' * 64}"]
    routes.each_with_index do |id, index|
      audio = "Kanto/Route-#{index}.ogg"
      File.write("Audio/BGM/#{audio}", "fixture")
      soundtrack << ["SCOPE", id, "ROUTE_#{index}", 0].join("\t")
      soundtrack << ["MAP", id, audio, 62 + index, 99].join("\t")
    end
    File.write("Data/blue-kanto-music.txt", soundtrack.join("\n") + "\n")
    stamp = Time.at(10_000)
    File.utime(stamp, stamp, "Data")

    $PokemonGlobal = Struct.new(:blue_regions).new({"version"=>1, "current"=>"KANTO"})
    $story_active = true
    ordinary = 6.times.map { PokemonFixture.new(Struct.new(:flags).new([])) }
    $player = Struct.new(:party, :badges).new(ordinary.dup, [])
    $PokemonStorage = BoxFixture.new
    game_map = MapFixture.new
    _, cold = measure { game_map.setup(routes[0]) }
    check(cold == 183, "cold start must verify 182 maps and the spawn, got #{cold}")
    check(game_map.map.bgm.name == "Kanto/Route-0.ogg", "Kanto Route 0 track lost")

    _, crossing = measure do
      check(game_map.setup(routes[1]) == :set_up, "map setup result changed")
      check(game_map.autoplay == "Kanto/Route-1.ogg", "expected Route 1 track on autoplay")
      check(game_map.autoplayAsCue == "Kanto/Route-1.ogg", "expected same track on cue")
      check(game_map.map.bgm.volume == 63 && game_map.map.bgm.pitch == 99, "audio settings changed")
    end
    check(crossing == (baseline ? 549 : 3), "warm setup/autoplay/cue checks: #{crossing}")
    valid, strict = measure { BlueRegionTravel.installed? }
    check(valid && strict == 183, "travel/title/HM-style queries must retain full gate")

    state = Marshal.dump($PokemonGlobal.blue_regions)
    valid, deposit = measure { BlueRegionalPolicy.auto_deposit }
    check(valid && deposit == (baseline ? 2379 : 183), "six-member enter-map checks: #{deposit}")
    check($player.party == ordinary && Marshal.dump($PokemonGlobal.blue_regions) == state,
          "ordinary team or regional state changed")
    legendary = PokemonFixture.new(Struct.new(:flags).new(["Legendary"]))
    $player.party[5] = legendary
    valid, deposit_special = measure { BlueRegionalPolicy.auto_deposit }
    check(valid && $PokemonStorage[0, 0].equal?(legendary), "special still must move to the existing PC")
    check($player.party == ordinary.first(5) && deposit_special == deposit,
          "special restriction changed order, cost or contents")
    $player.party.replace([legendary])
    check(!BlueRegionalPolicy.auto_deposit && $player.party == [legendary] && $PokemonStorage[0, 1].nil?,
          "must never strip the last available Pokémon")
    $player.party.replace(ordinary)

    $PokemonGlobal.blue_regions["current"] = "DECADES"
    check(game_map.setup(routes[1]) == :set_up && game_map.autoplay == "Native",
          "regional music leaked into legacy Decades")
    check(!BlueRegionalPolicy.auto_deposit, "legacy Decades entered regional PC logic")
    $PokemonGlobal.blue_regions["current"] = "KANTO"

    missing = format("Data/Map%03d.rxdata", other)
    File.unlink(missing)
    File.utime(stamp + 3, stamp + 3, "Data")
    valid, invalidation = measure { game_map.autoplay }
    check(valid == "Native" && invalidation > 1, "lost map did not clear cached eligibility")
    check(!BlueRegionTravel.installed?, "a missing unrelated map passed live integrity checks")
    File.write(missing, "fixture")
    File.utime(stamp + 6, stamp + 6, "Data")
    check(game_map.autoplay == "Kanto/Route-1.ogg", "a failed lookup was cached")
    File.unlink(missing)
    File.write("external", "fixture")
    File.symlink(File.expand_path("external"), missing)
    File.utime(stamp + 9, stamp + 9, "Data")
    check(game_map.autoplay == "Kanto/Route-1.ogg", "only cache eligibility differs for symlink maps")
    valid, symlink_warm = measure { game_map.autoplay }
    check(valid == "Kanto/Route-1.ogg" && symlink_warm == 183,
          "a symbolic map must not enable the plain-directory cache")
    File.unlink("external")
    check(game_map.autoplay == "Native", "broken symlink outside Data kept eligibility")
    File.unlink(missing)
    File.write(missing, "fixture")
    File.utime(stamp + 12, stamp + 12, "Data")

    File.write("Kanto pilot.json", "{}")
    $player.party.replace(ordinary.first(5) + [legendary])
    check(BlueRegionalPolicy.auto_deposit && $player.party.last.equal?(legendary) &&
          $PokemonStorage[0, 1].nil?, "standalone Kanto pilot acquired PC restrictions")
    puts "KANTO_ROUTE_FILE_CHECKS mode=#{baseline ? 'baseline' : 'candidate'} warm_setup_autoplay_cue=#{crossing} enter_map_six=#{deposit} strict_gate=#{strict}"
  end
end
