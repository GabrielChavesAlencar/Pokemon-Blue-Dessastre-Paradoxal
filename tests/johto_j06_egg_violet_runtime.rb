# Pure Ruby source test. Fake map transitions and no Game.exe/installed files.
class PokemonGlobalMetadata
  attr_accessor :blue_regions
end
Player = Struct.new(:has_pokedex, :has_pokegear)
module GameData
  module Species
    def self.get(species)
      Struct.new(:name).new(species.to_s)
    end
  end
end
module BlueRegions
  def self.local_achievements(record, region)
    record.fetch("badges", {}).fetch(region, [])
  end
end
module BlueRegionTravel
  def self.move_to(destination)
    $transfers << destination
  end
end
def _INTL(message, *args)
  args.each_with_index { |value, i| message = message.gsub("{#{i + 1}}", value.to_s) }
  message
end
def pbMessage(message)
  $messages << message
end
def pbFadeOutIn
  yield
end
def check(description)
  raise description unless yield
end
require ARGV.fetch(0)
$messages = []
$transfers = []
$player = Player.new(false, false)
$PokemonGlobal = PokemonGlobalMetadata.new
record = {"version" => 1, "current" => "JOHTO", "johto_pilot" => {"starter" => "CYNDAQUIL"}}
$PokemonGlobal.blue_regions = record
early = [602, 57, 37, 4]
south = [602, 6, 21, 4]
check("Cold gate must remain closed even if the optional Violet module is absent") do
  !BlueJohtoPilot.violet_gate_open? && !BlueJohtoPilot.violet_badge_earned?
end
require ARGV.fetch(1)
def try_gates(early, south)
  BlueJohtoPilot.violet_gate(*early)
  BlueJohtoPilot.violet_south_gate(*south)
end
try_gates(early, south)
check("Cold gates transferred unexpectedly") { $transfers.empty? }
flags = BlueJohtoPilot.progress
flags["mystery_egg"] = "false"
flags["mystery_egg_delivered"] = 1
check("Malformed delivery bypassed west gate") { !BlueJohtoPilot.violet_gate_open? }
check("Malformed quest flags were treated as real delivery") do
  !BlueJohtoPilot.elm && flags["mystery_egg_delivered"] == 1
end
check("Real acquisition did not replace an invalid value") do
  BlueJohtoPilot.mr_pokemon && $player.has_pokedex && flags["mystery_egg"] == true
end
check("Mr. Pokémon's quest was duplicated") { !BlueJohtoPilot.mr_pokemon }
try_gates(early, south)
check("Acquiring the egg alone unlocked a gate") { $transfers.empty? }
check("Elm did not record true handoff; or recorded it twice") do
  BlueJohtoPilot.elm && flags["mystery_egg_delivered"] == true && !BlueJohtoPilot.elm
end
try_gates(early, south)
check("The handoff only opens the first gate") { $transfers == [early] }
record["badges"] = {"KANTO" => ["ZEPHYR"]}
try_gates(early, south)
check("Achievement in a different region unlocked the southern gate") { $transfers == [early, early] }
record["badges"]["JOHTO"] = ["ZEPHYR"]
try_gates(early, south)
check("Both doors must work after a local badge") { $transfers == [early, early, early, south] }
flags.delete("mystery_egg_delivered")
check("Previously earned local badge should substitute on re-entry") { BlueJohtoPilot.violet_gate_open? }
record["current"] = "KANTO"
try_gates(early, south)
check("No Johto transfer outside Johto") { $transfers == [early, early, early, south] }
puts "JOHTO_J06_EGG_ELM_VIOLET_SOURCE_ONLY egg_handoff=1 gates=2 runtime_installed=false"
