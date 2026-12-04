# Source-only authoring and runtime check: no real game, map files, or saves.
module BlueJohtoPilot
  def self.regional_state
    $reg if $reg["current"] == "JOHTO"
  end
  def self.progress
    $flags
  end
end
module BlueRegions
  def self.local_achievements(record, region)
    record.fetch("badges", {}).fetch(region, [])
  end
  def self.award(record, region, badge)
    return false unless record["current"] == region
    (record["badges"][region] ||= []) << badge
    true
  end
end
module GameData
  module Trainer
    def self.exists?(*entry)
      $registry.include?(entry)
    end
  end
  module Item
    def self.try_get(symbol)
      Struct.new(:move).new(symbol == :TM045 ? :ATTRACT : :PROTECT)
    end
  end
end
module BlueStory
  def self.stage; $difficulty; end
end
module TrainerBattle
  def self.start(*args)
    $fights << args
    $winner
  end
end
Event = Struct.new(:name, :count) do
  def refresh; self.count += 1; end
end
def _INTL(line, *args); line; end
def pbMessage(line, options = nil, _cancel = nil)
  $messages << line
  return nil unless options
  callback, $quiz_hook = $quiz_hook, nil
  callback.call if callback
  $answers.shift
end
def pbReceiveItem(item)
  return false if $bag_full
  $items << item
  true
end
def check(desc)
  raise desc unless yield
end
require ARGV.fetch(0)
require ARGV.fetch(1)
$flags = {"ilex_passed" => "false"}
$reg = {"current" => "JOHTO", "badges" => {"JOHTO" => ["HIVE"]}}
$items = []; $fights = []; $messages = []
$game_self_switches = {}
gate = Event.new("JH_GOLDENROD_GYM_GATE", 0)
$game_map = Struct.new(:map_id, :events).new(991, {1 => gate, 2 => Event.new("OTHER", 0)})
type = BlueJohtoWhitneyAuthored::WHITNEY
$registry = [[type,"Whitney",0], [type,"Whitney",1]]
$difficulty = 3
check("Truthy Ilex opened the real authored radio") { !BlueJohtoWhitneyAuthored.radio(991) }
$flags["ilex_passed"] = true
$flags["goldenrod_whitney_won"] = "false"
check("Truthy win flag awarded Plain") { !BlueJohtoGoldenrod.whitney_badge && !BlueJohtoGoldenrod.plain_earned? }
$flags["goldenrod_radio_quiz"] = "false"
$flags["goldenrod_gym_pads_done"] = 1
check("Malformed flags opened the physical gate or started a battle") do
  !BlueJohtoWhitneyAuthored.pad(991,1,0) && !BlueJohtoWhitneyAuthored.gate(991,1) &&
    !BlueJohtoWhitneyAuthored.battle(991) && $fights.empty? && $game_self_switches.empty?
end
$flags.delete("goldenrod_gym_pads_done")
$answers = [1,0,0]
check("Wrong answers unlocked the Gym") { !BlueJohtoWhitneyAuthored.radio(991) }
$answers = [1,1,0]
$quiz_hook = proc { $reg["current"] = "KANTO" }
check("Late quiz choice updated the old region") { !BlueJohtoWhitneyAuthored.radio(991) && $flags["goldenrod_radio_quiz"] == "false" }
$reg["current"] = "JOHTO"
$answers = [1,1,0]
check("Valid quiz didn't finish once") do
  BlueJohtoWhitneyAuthored.radio(991) && $flags["goldenrod_radio_quiz"] == true && !BlueJohtoWhitneyAuthored.radio(991)
end
check("Unknown gate/action variants altered progress") do
  !BlueJohtoWhitneyAuthored.pad(991,1,0.0) && !BlueJohtoWhitneyAuthored.pad(991,2,0) &&
    !BlueJohtoWhitneyAuthored.pad(992,1,0) && !$flags.key?("goldenrod_gym_pad_step")
end
check("Out of order handled incorrectly") do
  !BlueJohtoWhitneyAuthored.pad(991,1,2) && $flags["goldenrod_gym_pad_step"] == 0
end
check("First two pads didn't record") { BlueJohtoWhitneyAuthored.pad(991,1,0) && BlueJohtoWhitneyAuthored.pad(991,1,1) }
$game_map.events.delete(1)
check("Completion persisted without real gate") do
  !BlueJohtoWhitneyAuthored.pad(991,1,2) && $flags["goldenrod_gym_pad_step"] == 2 &&
    !$flags.key?("goldenrod_gym_pads_done") && $game_self_switches.empty?
end
$game_map.events[1] = gate
check("Real ordered finish didn't open exactly once") do
  BlueJohtoWhitneyAuthored.pad(991,1,2) && $flags["goldenrod_gym_pads_done"] == true &&
    $game_self_switches[[991,1,"A"]] == true && BlueJohtoWhitneyAuthored.gate(991,1) && gate.count == 1
end
$registry.pop
check("Missing Master roster fell back to Normal") { !BlueJohtoWhitneyAuthored.battle(991) && $fights.empty? }
$registry << [type,"Whitney",1]
$winner = false
check("Loss awarded Plain or unlocked reward") { !BlueJohtoWhitneyAuthored.battle(991) && !BlueJohtoGoldenrod.plain_earned? && $items.empty? }
$winner = true
check("Win mutated badge before next dialogue") do
  BlueJohtoWhitneyAuthored.battle(991) && !BlueJohtoGoldenrod.plain_earned? &&
    $fights == [[type,"Whitney",1],[type,"Whitney",1]]
end
$reg, $flags = Marshal.load(Marshal.dump([$reg, $flags]))
$bag_full = true
check("Winning receipt not reloadable or TM was dropped into full bag") do
  BlueJohtoWhitneyAuthored.battle(991) && BlueJohtoGoldenrod.plain_earned? && $items.empty?
end
$bag_full = false
check("TM grant not idempotent or selected wrong move") do
  BlueJohtoWhitneyAuthored.battle(991) && !BlueJohtoWhitneyAuthored.battle(991) &&
    $items == [:TM045] && $fights.length == 2 &&
    $reg["badges"]["JOHTO"].count("PLAIN") == 1
end
puts "JOHTO_J09_RADIO_PADS_WHITNEY_SOURCE_ONLY"
