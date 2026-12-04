# Source-only with fake entities, inventory and battles; no native map or save.
module BlueJohtoPilot
  def self.regional_state; $record if $record["current"] == "JOHTO"; end
  def self.progress; $flags; end
end
module BlueRegions
  def self.local_achievements(record, region); record["achievements"].fetch(region, []); end
  def self.award(record, region, badge)
    return false unless record["current"] == region && !local_achievements(record,region).include?(badge)
    (record["achievements"][region] ||= []) << badge
    true
  end
  def self.crystal_total(record,native); native + local_achievements(record,"JOHTO").size; end
end
module GameData
  module Trainer
    def self.exists?(*args); $registered.include?(args); end
  end
  module Item
    def self.try_get(key)
      Struct.new(:is_key_item?, :price, :field_use, :battle_use, :move).new(
        key == :SECRETPOTION, 0, 0, 0, key == :TM77 ? :DYNAMICPUNCH : nil)
    end
  end
end
module BlueStory
  def self.stage; 3; end
end
module TrainerBattle
  def self.start(*args)
    $battles << args
    $battle_hook.call if $battle_hook
    $win
  end
end
Bag = Class.new(Array) { def has?(item); include?(item); end }
Event = Struct.new(:name,:refreshes) { def refresh; self.refreshes += 1; end }
def _INTL(s,*); s; end
def pbMessage(*); end
def pbConfirmMessage(*)
  hook, $confirm_hook = $confirm_hook, nil
  hook.call if hook
  !$declined
end
def pbReceiveItem(item,n)
  return false if $bag_full
  n.times { $bag << item }
  true
end
def check(reason)
  raise reason unless yield
end
ARGV.each { |p| require p }
$record = {"current"=>"JOHTO","achievements"=>{"KANTO"=>["FOG"],"JOHTO"=>[]}}
$flags = {}
$bag = Bag.new
$game_map = Struct.new(:map_id,:events).new(990,{})
$game_self_switches = {}
$player = Struct.new(:party).new([Struct.new(:able?).new(true)])
$battles = []
$registered = [[BlueJohtoChuckGym::LEADER,"Chuck",1]]
check("No request authorized medicine") { !BlueJohtoCianwoodPharmacy.dispense(990) && $bag.empty? }
check("Jasmine request not recorded") { BlueJohtoOlivineLighthouse.jasmine(990) }
$game_map.map_id = 991
$bag << :SECRETPOTION
check("Unlicensed bag possession became a prescription") do
  !BlueJohtoCianwoodPharmacy.carries_prescription? && !BlueJohtoCianwoodPharmacy.dispense(991) && $bag.size == 1
end
$bag.clear
$bag_full = true
check("Failed grant recorded a prescription") { !BlueJohtoCianwoodPharmacy.dispense(991) && !BlueJohtoCianwoodPharmacy.issued? }
$bag_full = false
check("Prescription is not exactly one native item") do
  BlueJohtoCianwoodPharmacy.dispense(991) && BlueJohtoCianwoodPharmacy.carries_prescription? &&
    !BlueJohtoCianwoodPharmacy.dispense(991) && $bag == [:SECRETPOTION]
end
$game_map.map_id = 992
curtain = Event.new(BlueJohtoChuckGym::CURTAIN,0)
foreign = Event.new("UNRELATED_EVENT",0)
$game_map.events = {1=>curtain,2=>foreign}
check("Unrelated actor bound before confirmation") do
  !BlueJohtoChuckGym.valve(992,2,:west) && !$flags.key?(BlueJohtoChuckGym::SAVE_KEY) && $game_self_switches.empty?
end
$confirm_hook = proc { $game_map.events[1] = curtain.dup }
check("Replaced same-name actor bound after confirmation") do
  !BlueJohtoChuckGym.valve(992,1,:west) && !$flags.key?(BlueJohtoChuckGym::SAVE_KEY)
end
$game_map.events[1] = curtain
check("Real puzzle failed to open once") do
  BlueJohtoChuckGym.valve(992,1,:west) && $game_self_switches.empty? &&
    BlueJohtoChuckGym.valve(992,1,:east) && BlueJohtoChuckGym.valve(992,1,:east) &&
    $game_self_switches[[992,1,"A"]] == true && curtain.refreshes == 1 && foreign.refreshes == 0
end
check("Foreign Fog or wrong gate allowed battle") do
  !BlueJohtoChuckGym.battle(992,1,:TM77) && !BlueJohtoChuckGym.battle(992,2,:TM77) && $battles.empty?
end
$record["achievements"]["JOHTO"] = ["FOG"]
$game_self_switches[[992,1,"A"]] = "false"
check("Truthy foreign switch allowed battle") { !BlueJohtoChuckGym.battle(992,1,:TM77) && $battles.empty? }
$game_self_switches[[992,1,"A"]] = true
$win = false
check("Loss gave Storm") { !BlueJohtoChuckGym.battle(992,1,:TM77) && !BlueJohtoEcruteak.earned?("STORM") }
$win = true
$battle_hook = proc { $game_map.events[1] = curtain.dup }
check("Curtain changed during battle yet Storm awarded") do
  !BlueJohtoChuckGym.battle(992,1,:TM77) && !BlueJohtoEcruteak.earned?("STORM") &&
    !$flags[BlueJohtoChuckGym::SAVE_KEY]["won"]
end
$battle_hook = nil
$game_map.events[1] = curtain
$bag_full = true
check("Storm was not recorded once when reward is pending") do
  !BlueJohtoChuckGym.battle(992,1,:TM77) && BlueJohtoEcruteak.earned?("STORM") && $bag == [:SECRETPOTION]
end
$record, $flags = Marshal.load(Marshal.dump([$record,$flags]))
$bag_full = false
n = $battles.length
check("Reward duplicated or serious inventory drift occurred") do
  BlueJohtoChuckGym.battle(992,1,:TM77) && BlueJohtoChuckGym.battle(992,1,:TM77) &&
    $battles.length == n && $bag == [:SECRETPOTION,:TM77] &&
    $record["achievements"]["JOHTO"].count("STORM") == 1
end
puts "JOHTO_J12_CHUCK_CURTAIN_CLINIC_SOURCE_ONLY"
