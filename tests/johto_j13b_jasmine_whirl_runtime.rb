# Model only: authored actors, bag operations, and Whirlpool gate registration.
module BlueJohtoPilot
  def self.regional_state; $record if $record["current"] == "JOHTO"; end
  def self.progress; $flags; end
end
module BlueJohtoOlivineLighthouse
  def self.progress; $flags if BlueJohtoPilot.regional_state; end
end
module BlueRegions
  def self.local_achievements(record, region); record["achievements"].fetch(region, []); end
  def self.award(record, region, badge)
    return false unless record["current"] == region && !local_achievements(record,region).include?(badge)
    (record["achievements"][region] ||= []) << badge
    true
  end
  def self.crystal_total(record, native); native + local_achievements(record,"JOHTO").size; end
  def self.field_access(record, region, action, ready)
    ready && region == "JOHTO" && action == "WHIRLPOOL" &&
      local_achievements(record,region).include?("GLACIER") ? :allowed : :denied
  end
end
module EventHandlers
  def self.add(*args); end
end
module BlueJohtoCoastalReturn
  def self.configured?; true; end
  def self.route41_native_arrival?; $coastal_receipt; end
end
module BlueJohtoWhirlpoolField
  def self.configured_for?(key); key == :HM06 && $field_ready; end
end
module BlueRegionTravel
  def self.move_to(tuple)
    $transfers << tuple
    $game_map.map_id = tuple[0]
    $game_player.x = tuple[1] + ($landing_drift ? 1 : 0)
    $game_player.y = tuple[2]
  end
end
module GameData
  module Trainer
    def self.exists?(*args); args == [BlueJohtoJasmineBattle::LEADER,"Jasmine",1]; end
  end
  module Item
    def self.try_get(item)
      case item
      when :TM23 then Struct.new(:is_TM?,:move,:pocket).new(true,:IRONTAIL,2)
      when :HM06 then Struct.new(:is_HM?,:move).new(true,:WHIRLPOOL)
      end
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
class Bag
  attr_reader :pockets
  def initialize; @pockets = {1=>[[:HM06,1]], 2=>[[:OTHER_TM,2]]}; end
  def quantity(item)
    pockets.values.flatten(1).select { |row| row[0] == item }.sum { |row| row[1] }
  end
  def has?(item); quantity(item) > 0; end
  def add_all(item,n)
    pockets[2] << [item,n]
    !$partial
  end
end
Event = Struct.new(:name,:character_name,:x,:y,:through)
PartyMon = Struct.new(:able?) { def hasMove?(move); move == :WHIRLPOOL; end }
def pbRgssExists?(*); true; end
def pbFadeOutIn; yield; end
def _INTL(s,*); s; end
def pbMessage(*); end
def pbConfirmMessage(*)
  hook, $confirm_hook = $confirm_hook, nil
  hook.call if hook
  true
end
def check(reason)
  raise reason unless yield
end
ARGV.each { |p| require p }
$record = {"current"=>"JOHTO","achievements"=>{"JOHTO"=>["STORM"],"KANTO"=>["GLACIER"]}}
$flags = {BlueJohtoAmphyCure::LEDGER=>{"completed"=>true,"dose"=>1,"return"=>"surf"}}
$bag = Bag.new
$player = Struct.new(:party).new([PartyMon.new(true)])
actor = Event.new("JH_J13_JASMINE_RESIDENCE_LEADER","Sprite",3,3,false)
$game_map = Struct.new(:map_id,:events).new(990,{1=>actor})
$game_player = Struct.new(:x,:y,:direction).new(2,3,6)
$game_self_switches = {[990,1,"A"]=>true}
$battles = []; $transfers = []
check("Residence fixture registration failed") { BlueJohtoJasmineResidence.register(991,1,990,1,[3,4]) }
$win = true
$confirm_hook = proc { $game_map.events[1] = actor.dup }
check("A swapped Jasmine actor entered battle") { !BlueJohtoJasmineBattle.challenge(990,1,:TM23) && $battles.empty? }
$game_map.events[1] = actor
$win = false
check("A loss earned Mineral") { !BlueJohtoJasmineBattle.challenge(990,1,:TM23) && !BlueJohtoJasmineBattle.local?($record,"MINERAL") }
$win = true
$battle_hook = proc { $game_map.events[1] = actor.dup }
check("Swapped actor after win received Mineral") do
  !BlueJohtoJasmineBattle.challenge(990,1,:TM23) && !$flags.key?(BlueJohtoJasmineBattle::SAVE_KEY)
end
$game_map.events[1] = actor
$battle_hook = nil
$partial = true
before = Marshal.dump($bag.pockets)
check("Partial TM delivery didn't roll back without duplicating Mineral") do
  !BlueJohtoJasmineBattle.challenge(990,1,:TM23) && Marshal.dump($bag.pockets) == before &&
  BlueJohtoJasmineBattle.local?($record,"MINERAL")
end
$partial = false
$record, $flags = Marshal.load(Marshal.dump([$record,$flags]))
n = $battles.length
check("Deferred Iron Tail replayed battle or duplicated Mineral/item") do
  BlueJohtoJasmineBattle.challenge(990,1,:TM23) && BlueJohtoJasmineBattle.challenge(990,1,:TM23) &&
    $battles.size == n && $bag.quantity(:TM23) == 1 &&
    $record["achievements"]["JOHTO"].count("MINERAL") == 1
end

$flags["rocket_hq_cleared"] = true
$flags["rocket_hq_whirlpool_received"] = true
$coastal_receipt = true
$field_ready = true
sides = [:NE,:NW,:SE,:SW]
bindings = sides.each_with_index.to_h do |side,index|
  [side,[index+1,index+5,[644,index+2,10,8],[643,index+2,20,2],[index+2,30]]]
end
bad = Marshal.load(Marshal.dump(bindings))
bad[:NE][2][0] = 644.0
check("Float map ID registered as exact") { !BlueJohtoWhirlIslandGuard.register(:HM06,bad) }
bad = Marshal.load(Marshal.dump(bindings))
bad[:NE][2][3] = 8.0
check("Float facing registered as exact") { !BlueJohtoWhirlIslandGuard.register(:HM06,bad) }
check("Valid four-mouth register refused") { BlueJohtoWhirlIslandGuard.register(:HM06,bindings) }
events = {}
sides.each_with_index do |side,index|
  events[index+1] = Event.new("JH_J13_WHIRL_#{side}_SEALED","Cave",index+3,4,false)
  events[index+5] = Event.new("JH_J14_WHIRLPOOL_EFFECT_#{side}","Water",index+3,4,true)
end
$game_map = Struct.new(:map_id,:events).new(643,events)
$game_self_switches = {[643,5,"A"]=>true}
$game_player.x, $game_player.y = 2,4
check("Kanto Glacier opened Whirl") { !BlueJohtoWhirlIslandGuard.enter(643,:NE,1) && $transfers.empty? }
$record["achievements"]["JOHTO"] << "GLACIER"
events[5].through = "false"
check("Malformed effect opened Whirl") { !BlueJohtoWhirlIslandGuard.enter(643,:NE,1) && $transfers.empty? }
events[5].through = true
$game_self_switches.clear
check("No physical Whirlpool receipt opened Whirl") { !BlueJohtoWhirlIslandGuard.enter(643,:NE,1) && $transfers.empty? }
sides.each_with_index do |side,index|
  $game_map.map_id = 643
  $game_player.x,$game_player.y,$game_player.direction = index+2,4,6
  $game_self_switches = {[643,index+5,"A"]=>true}
  check("Reviewed mouth didn't reach its unique destination") do
    BlueJohtoWhirlIslandGuard.enter(643,side,index+1) && $game_map.map_id == 644 &&
      [$game_player.x,$game_player.y] == bindings[side][2][1,2]
  end
end
check("Four receipts overlap") { $transfers.uniq.size == 4 }
puts "JOHTO_J13B_JASMINE_MINERAL_WHIRL_FOUR_SOURCE_ONLY"
