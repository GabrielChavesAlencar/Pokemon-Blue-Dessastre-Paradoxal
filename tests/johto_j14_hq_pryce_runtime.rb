# Authored stage contract with inert engine services; no map files or saves.
module BlueJohtoPilot
  def self.regional_state; $state if $state["current"] == "JOHTO"; end
  def self.progress; $flags; end
end
module BlueRegions
  def self.local_achievements(record, region); record["achievements"].fetch(region, []); end
  def self.crystal_total(record,native); native + local_achievements(record,"JOHTO").size; end
  def self.award(record,region,key)
    return false unless record["current"] == region
    (record["achievements"][region] ||= []) << key
    true
  end
end
module EventHandlers
  def self.add(*); end
end
module BlueStory
  def self.stage; 3; end
end
module GameData
  module Trainer
    def self.exists?(*args); args == [BlueJohtoPryce::LEADER,"Pryce",1]; end
  end
  module Item
    def self.try_get(key)
      return nil unless key == :TM66
      Struct.new(:is_TM?,:move,:pocket).new(true,:ICYWIND,1)
    end
  end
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
  def initialize; @pockets = {1=>[[:OTHER,2]]}; end
  def quantity(item); pockets[1].select { |r| r[0] == item }.sum { |r| r[1] }; end
  def add_all(item,n)
    pockets[1] << [item,n]
    !$partial
  end
end
Actor = Struct.new(:name,:x,:y,:refreshes) { def refresh; self.refreshes += 1; end }
def _INTL(s,*); s; end
def pbMessage(*); end
def pbRgssExists?(*); true; end
def pbConfirmMessage(*)
  hook,$confirm_hook = $confirm_hook,nil
  hook.call if hook
  true
end
def check(reason)
  raise reason unless yield
end
ARGV.each { |p| require p }
$state = {"current"=>"JOHTO","achievements"=>{"KANTO"=>["MINERAL"],"JOHTO"=>[]}}
$flags = {"rocket_hq_cleared"=>true}
$bag = Bag.new
$player = Struct.new(:party).new([Struct.new(:able?).new(true)])
$game_player = Struct.new(:x,:y,:direction).new(8,2,8)
pryce = Actor.new(BlueJohtoPryce::PREFIX+"PRYCE",8,1,0)
gate = Actor.new(BlueJohtoPryce::PREFIX+"GATE",8,3,0)
$game_map = Struct.new(:map_id,:events).new(994,{1=>gate,2=>pryce})
$game_self_switches = {}
$battles = []
names = BlueJohtoRocketHQ::INTERIOR.each_with_index.to_h { |name,index| [name,index+1] }
check("No HQ registration") { BlueJohtoRocketHQ.register([990,991,992,993],names,[[1,1],[1,2],[1,3],[1,4]]) }
check("No Pryce gym registration") { BlueJohtoPryce.register(994,1,[8,11]) }
$flags[BlueJohtoPryce::KEY] = {"west"=>true,"east"=>true,"gate"=>true}
check("Legacy HQ flag plus foreign Mineral unlocked battle") do
  !BlueJohtoPryce.battle(994,:TM66) && $battles.empty?
end
$state["achievements"]["JOHTO"] << "MINERAL"
hq = BlueJohtoRocketHQ::BOOL.to_h { |key| [key,true] }
hq["electrodes"] = {"1"=>"defeated","2"=>"caught"}
$flags[BlueJohtoRocketHQ::KEY] = hq
check("Incomplete Electrode bank opened Pryce") do
  !BlueJohtoRocketHQ.progress && !BlueJohtoPryce.battle(994,:TM66) && $battles.empty?
end
hq["electrodes"]["3"] = "defeated"
check("Exact three-outcome HQ receipt was rejected") { BlueJohtoPryce.hq_done? }
$win = true
$confirm_hook = proc { $game_map.events[2] = pryce.dup }
check("Replaced Pryce actor could begin") { !BlueJohtoPryce.battle(994,:TM66) && $battles.empty? }
$game_map.events[2] = pryce
$win = false
check("Loss awarded Glacier") { !BlueJohtoPryce.battle(994,:TM66) && !BlueJohtoPryce.earned?("GLACIER") }
$win = true
$battle_hook = proc { hq["electrodes"].delete("3") }
check("Replaced HQ gate silently accepted late win") do
  !BlueJohtoPryce.battle(994,:TM66) && !$flags[BlueJohtoPryce::KEY].key?("won") && !BlueJohtoPryce.earned?("GLACIER")
end
$battle_hook = nil
hq["electrodes"]["3"] = "defeated"
$partial = true
before = Marshal.dump($bag.pockets)
check("Valid fight didn't earn Glacier or partial Icy Wind mutated inventory") do
  !BlueJohtoPryce.battle(994,:TM66) && BlueJohtoPryce.earned?("GLACIER") && Marshal.dump($bag.pockets) == before
end
$partial = false
$state,$flags = Marshal.load(Marshal.dump([$state,$flags]))
n = $battles.size
check("Retry duplicate on Glacier or pending TM") do
  BlueJohtoPryce.battle(994,:TM66) && BlueJohtoPryce.battle(994,:TM66) &&
    $state["achievements"]["JOHTO"].count("GLACIER") == 1 && $bag.quantity(:TM66) == 1 &&
    $battles.size == n && $battles.all? { |args| args == [BlueJohtoPryce::LEADER,"Pryce",1] }
end
puts "JOHTO_J14_AUTHORED_HQ_THREE_OUTCOMES_PRYCE_SOURCE_ONLY"
