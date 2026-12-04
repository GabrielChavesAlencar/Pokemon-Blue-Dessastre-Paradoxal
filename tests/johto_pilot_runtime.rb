# Pure Ruby harness. No game/ files, no engine, no map source required.
require "tmpdir"

class PokemonGlobalMetadata
  attr_accessor :blue_regions
end

class JohtoDummyPlayer
  attr_reader :party, :healed
  attr_accessor :has_pokegear, :has_pokedex
  def initialize
    @party = []
    @healed = 0
    @has_pokegear = false
    @has_pokedex = false
  end
  def heal_party
    @healed += 1
  end
end

JohtoDummyMap = Struct.new(:map_id, :events)
JohtoDummyEvent = Struct.new(:name, :refreshes) do
  def refresh
    self.refreshes += 1
  end
end

module GameData
  module Species
    def self.get(symbol)
      Struct.new(:name).new(symbol.to_s.capitalize)
    end
  end
end

module TrainerBattle
  @history = []
  @outcome = true
  class << self
    attr_reader :history
    attr_accessor :outcome
    def start(*args)
      @history << args
      @outcome
    end
  end
end

def _INTL(template, *args)
  args.each_with_index { |value, idx| template = template.gsub("{#{idx + 1}}", value.to_s) }
  template
end

$questions = []
$messages = []
$give_pokemon = true
$battles = []
def pbMessage(message, choices = nil, default = nil)
  $messages << message
  choices ? $questions.shift : nil
end
def pbConfirmMessage(message)
  $messages << message
  $confirm_starter != false
end
def pbAddPokemonSilent(species, level)
  return false unless $give_pokemon
  $player.party << [species, level]
  true
end
def setBattleRule(rule)
  $battles << rule
end

def check(condition, description)
  raise description unless condition
end

require ARGV.fetch(0)
Dir.mktmpdir("johto-pilot-test-") do |dir|
  Dir.chdir(dir) do
    Dir.mkdir("Data") # Isolated pilot marker folder; never the actual game/Data.
    $PokemonGlobal = PokemonGlobalMetadata.new
    $PokemonGlobal.blue_regions = {"version"=>1, "current"=>"DECADES"}
    $player = JohtoDummyPlayer.new
    $game_self_switches = {}
    $game_map = JohtoDummyMap.new(676, {
      4=>JohtoDummyEvent.new("JH_STARTER_CHIKORITA", 0),
      5=>JohtoDummyEvent.new("JH_STARTER_CYNDAQUIL", 0),
      6=>JohtoDummyEvent.new("JH_STARTER_TOTODILE", 0),
      7=>JohtoDummyEvent.new("JH_ELM", 0),
      8=>JohtoDummyEvent.new("JH_STARTER_SIDE_QUEST", 0)
    })
    previous = Marshal.dump($PokemonGlobal.blue_regions)
    check(!BlueJohtoPilot.mother, "Johto mother should not run in Decades")
    check(!BlueJohtoPilot.elm, "Johto Elm should not run in Decades")
    check(!BlueJohtoPilot.choose_starter, "Johto starter cannot be taken from Decades")
    check(!BlueJohtoPilot.choose_starter_from_ball(:CHIKORITA), "Decades cannot receive Johto starter from ball")
    check(!BlueJohtoPilot.rival, "Johto rival cannot run in Decades")
    check(Marshal.dump($PokemonGlobal.blue_regions) == previous, "Johto polluted Decades")
    $PokemonGlobal.blue_regions["current"] = "KANTO"
    check(!BlueJohtoPilot.choose_starter, "Johto starter cannot be taken from Kanto")
    check(!BlueJohtoPilot.choose_starter_from_ball(:TOTODILE), "Kanto cannot receive Johto ball starter")
    check(!$PokemonGlobal.blue_regions.key?("johto_pilot"), "Kanto save got Johto flags")

    $PokemonGlobal.blue_regions["current"] = "JOHTO"
    check(BlueJohtoPilot.mother, "Initial mother conversation missing")
    check(!BlueJohtoPilot.mother, "Mother intro repeated")
    check(!BlueJohtoPilot.choose_starter_from_ball(:CYNDAQUIL), "Must talk to Elm first")
    BlueJohtoPilot.progress["elm_intro"] = "false"
    check(!BlueJohtoPilot.choose_starter_from_ball(:CYNDAQUIL), "Malformed intro flag unlocked the starter")
    check(BlueJohtoPilot.elm, "Elm intro missing")
    check(!BlueJohtoPilot.choose_starter, "Old Elm dialogue must not grant starter")
    check(!BlueJohtoPilot.choose_starter_from_ball(:PIKACHU), "Unlisted ball species granted")
    check($player.party.empty?, "Elm dialogue gave starter without clicking ball")
    check(!$player.has_pokegear && $game_self_switches.empty?, "Elm unlocked gear or hid balls before choice")

    $give_pokemon = false
    check(!BlueJohtoPilot.choose_starter_from_ball(:CYNDAQUIL), "Failed party add was marked successful")
    check(BlueJohtoPilot.starter.nil?, "Failed starter persisted")
    $give_pokemon = true
    $confirm_starter = false
    check(!BlueJohtoPilot.choose_starter_from_ball(:CYNDAQUIL), "Declining a ball must not grant it")
    $confirm_starter = true
    check(BlueJohtoPilot.choose_starter_from_ball(:CYNDAQUIL), "Cyndaquil ball did not grant starter")
    check($player.party == [[:CYNDAQUIL, 5]], "Wrong starter or level")
    check(BlueJohtoPilot.starter == :CYNDAQUIL, "Starter not saved")
    check($player.has_pokegear, "Successful starter should unlock the Pokégear")
    check($game_self_switches.keys.sort == [[676, 4, "B"], [676, 5, "B"], [676, 6, "B"]],
          "Did not hide precisely the three starter balls")
    check($game_map.events.values.map(&:refreshes) == [1, 1, 1, 0, 0], "Wrong map event refreshed")
    check(BlueJohtoPilot.rival_species == :TOTODILE, "Rival must counter Cyndaquil")
    check(BlueJohtoPilot.rival_version == 1, "Wrong rival PBS version")
    check(!BlueJohtoPilot.choose_starter_from_ball(:TOTODILE), "Second ball gave duplicate")
    check(!BlueJohtoPilot.choose_starter, "Elm dialogue gave duplicate")
    check($player.party.size == 1, "Extra starter was duplicated")

    File.write(BlueJohtoPilot::RIVAL_READY, "BLUE_JOHTO_RIVAL_V1_READY\n")
    check(!BlueJohtoPilot.rival, "Silver should not battle before the Mystery Egg")
    BlueJohtoPilot.progress["mystery_egg"] = "false"
    BlueJohtoPilot.progress["mystery_egg_delivered"] = 1
    check(!BlueJohtoPilot.rival && TrainerBattle.history.empty?, "Malformed egg flags enabled Silver")
    BlueJohtoPilot.progress.delete("mystery_egg")
    BlueJohtoPilot.progress.delete("mystery_egg_delivered")
    check(BlueJohtoPilot.mr_pokemon && $player.has_pokedex, "Mystery Egg / Pokédex not unlocked")
    check(!BlueJohtoPilot.mr_pokemon, "Mystery Egg was awarded twice")
    File.delete(BlueJohtoPilot::RIVAL_READY)
    check(!BlueJohtoPilot.rival, "Uninstalled rival PBS should be blocked")
    check(TrainerBattle.history.empty?, "Rival started without approved PBS")
    File.write(BlueJohtoPilot::RIVAL_READY, "BAD MARKER")
    check(!BlueJohtoPilot.rival, "Invalid rival marker allowed")
    File.binwrite(BlueJohtoPilot::RIVAL_READY, "BLUE_JOHTO_RIVAL_V1_READY" + " " * 128 + "wrong owner")
    check(!BlueJohtoPilot.rival && TrainerBattle.history.empty?, "Oversized prefix marker enabled Silver")
    File.binwrite(BlueJohtoPilot::RIVAL_READY, "BLUE_JOHTO_RIVAL_V1_READY\r\n")
    TrainerBattle.outcome = false
    check(!BlueJohtoPilot.rival && !BlueJohtoPilot.rival_fought?, "Loss marked Silver as defeated")
    check($player.healed == 1, "Loss should heal player and permit a rematch")
    TrainerBattle.outcome = true
    check(BlueJohtoPilot.rival, "Rival battle rematch did not start when vetted marker exists")
    check(TrainerBattle.history == [[:BLUE_JOHTO_RIVAL, "Rival", 1]] * 2,
          "Trainer selection or version mismatched")
    check($battles == ["canLose", "canLose"], "Rival did not use canLose")
    check($player.healed == 2, "Player was not healed after both tutorial battles")
    check(BlueJohtoPilot.rival_fought?, "Rival battle flag missing")
    check(!BlueJohtoPilot.rival, "Rival battle repeated on same save")
    check(TrainerBattle.history.size == 2, "Rival battle duplicated")

    saved = Marshal.dump($PokemonGlobal.blue_regions)
    $PokemonGlobal.blue_regions = Marshal.load(saved)
    check(BlueJohtoPilot.starter == :CYNDAQUIL, "Save/reload lost starter")
    check(BlueJohtoPilot.rival_fought?, "Save/reload lost rival progress")
    check(!BlueJohtoPilot.choose_starter_from_ball(:CHIKORITA), "Reload re-awarded starter")
    $PokemonGlobal.blue_regions["current"] = "DECADES"
    check(!BlueJohtoPilot.rival, "Old region got Johto event after travel")
  end
end

puts "JOHTO_PILOT_STORY_GUARDS_OK"
