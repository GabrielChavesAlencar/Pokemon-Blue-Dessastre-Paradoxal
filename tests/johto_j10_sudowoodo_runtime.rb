# Inert outcome and transport stubs, no native game, save file or real maps.
module BlueJohtoPilot
  def self.regional_state
    $record if $record["current"] == "JOHTO"
  end
  def self.progress; $flags; end
end
module BlueRegions
  def self.local_achievements(record, region); record["badges"].fetch(region, []); end
end
module GameData
  module Item
    def self.try_get(key)
      return unless key == :SQUIRTBOTTLE
      Struct.new(:is_key_item?).new(true)
    end
  end
  module Species
    def self.exists?(key); key == :SUDOWOODO; end
  end
end
module BlueRegionTravel
  def self.move_to(destination)
    $transfers << destination
    $game_map.map_id = destination[0] unless $failed_transfer
  end
end
module WildBattle
  def self.start_core(*args)
    $battles << args
    $battle_hook.call if $battle_hook
    $outcome
  end
end
def _INTL(line, *args); line; end
def pbMessage(*args); end
def pbConfirmMessage(*args); !$declined; end
def pbFadeOutIn; yield; end
def pbReceiveItem(key)
  return false if $bag_full
  $bag << key
  true
end
class Bag < Array
  def has?(key); include?(key); end
end
Event = Struct.new(:name, :count) do
  def refresh; self.count += 1; end
end
def check(reason)
  raise reason unless yield
end
ARGV.each { |p| require p }
[["caught",4],["defeated",1]].each do |value, native_code|
  $record = {"current"=>"JOHTO", "badges"=>{"KANTO"=>["PLAIN"]}}
  $flags = {"ilex_passed"=>true}
  $bag = Bag.new
  $player = Struct.new(:party).new([Struct.new(:able?).new(true)])
  tree = Event.new("JH_S36_SUDOWOODO", 0)
  $game_map = Struct.new(:map_id,:events).new(637,{2=>tree})
  $game_self_switches = {}; $battles = []; $transfers = []
  check("Foreign Plain granted bottle") { !BlueJohtoRoute36.florist(637) }
  $record["badges"]["JOHTO"] = ["PLAIN"]
  $bag_full = true
  check("Failed bag insert claimed bottle") { !BlueJohtoRoute36.florist(637) && !$flags.key?("goldenrod_squirtbottle_received") }
  $bag_full = false
  check("Bottle award not idempotent") do
    BlueJohtoRoute36.florist(637) && !BlueJohtoRoute36.florist(637) && $bag == [:SQUIRTBOTTLE]
  end
  $flags["route36_sudowoodo_cleared"] = true
  $flags["route36_sudowoodo_result"] = "fled"
  check("Invalid receipt or nonboolean requirement unlocked Route 37") do
    !BlueJohtoRoute36.forward(637,638,3,5,8,true) &&
      !BlueJohtoRoute36.forward(637,638,3,5,8,nil) && $transfers.empty?
  end
  $game_map.map_id = 638
  check("Invalid receipt unlocked Ecruteak") do
    !BlueJohtoEcruteakArrival.forward(638,605,3,5,8) && $transfers.empty?
  end
  $game_map.map_id = 637
  $flags.delete("route36_sudowoodo_cleared")
  $flags.delete("route36_sudowoodo_result")
  $flags["goldenrod_squirtbottle_received"] = "false"
  check("Malformed bottle status started a battle") do
    !BlueJohtoRoute36.tree(637,2) && $battles.empty? && tree.count == 0
  end
  $flags["goldenrod_squirtbottle_received"] = true
  $declined = true
  check("Decline started a battle") { !BlueJohtoRoute36.tree(637,2) && $battles.empty? }
  $declined = false
  [0,2,3,true,1.0].each do |code|
    $outcome = code
    check("A non-victory hid the native blocker") do
      !BlueJohtoRoute36.tree(637,2) && !$flags.key?("route36_sudowoodo_result") && tree.count == 0
    end
  end
  $outcome = native_code
  $battle_hook = proc { $record["current"] = "KANTO" }
  check("A foreign result persisted a receipt") do
    !BlueJohtoRoute36.tree(637,2) && !$flags.key?("route36_sudowoodo_result")
  end
  $battle_hook = nil
  $record["current"] = "JOHTO"
  check("Native success mock didn't clear the blocker") do
    BlueJohtoRoute36.tree(637,2) && $flags["route36_sudowoodo_result"] == value &&
      $game_self_switches[[637,2,"A"]] == true
  end
  fought = $battles.length
  $flags = Marshal.load(Marshal.dump($flags))
  check("Synthetic reload repeated the battle or blocked the route") do
    BlueJohtoRoute36.tree(637,2) && fought == $battles.length &&
      BlueJohtoRoute36.forward(637,638,3,5,8,true)
  end
  $failed_transfer = true
  check("A failed Ecruteak transfer wrote legacy travel flags") do
    !BlueJohtoEcruteakArrival.forward(638,605,3,5,8) && !$flags.key?("ecruteak_visited")
  end
  $failed_transfer = false
  check("Valid receipt did not arrive and initialize the exact city context") do
    BlueJohtoEcruteakArrival.forward(638,605,3,5,8) && $game_map.map_id == 605 &&
      $flags["route36_opened"] == true && $flags["route37_visited"] == true && $flags["ecruteak_visited"] == true
  end
end
puts "JOHTO_J10_SUDOWOODO_TWO_VALID_OUTCOMES_SOURCE_ONLY"
