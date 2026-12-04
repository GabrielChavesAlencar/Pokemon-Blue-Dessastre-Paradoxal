# Inert battle transport, Champion party & receipts; no runtime profiles or Hall save.
module BlueJohtoTohjoFalls
  def self.mid?(x); x.is_a?(Integer) && x > 0; end
  def self.point?(p); p.is_a?(Array) && p.length == 2 && p.all? { |v| v.is_a?(Integer) }; end
end
module BlueJohtoVictoryRoad
  def self.silver_defeated?; $silver == true; end
end
module BlueJohtoLeague
  def self.eight_badges?; $badge_count == 8; end
  def self.progress; $flags; end
end
module EventHandlers
  def self.add(*); end
end
class Pokemon < Struct.new(:personalID,:level)
  def egg?; false; end
  def able?; true; end
end
module BlueStory
  def self.stage; 3; end
end
module GameData
  module Trainer
    def self.try_get(*args); Struct.new(:id).new(args); end
  end
end
module BlueRegionTravel
  def self.move_to(goal)
    $moves << goal.dup
    $game_map.map_id,$game_player.x,$game_player.y,$game_player.direction = goal
    $game_map.events = $rooms.fetch(goal[0])
  end
end
module TrainerBattle
  def self.start_core(*args)
    $battles << args
    $battle_hook.call if $battle_hook
    $outcome
  end
end
def _INTL(s,*); s; end
def pbMessage(*); end
def pbConfirmMessage(*)
  hook,$hook = $hook,nil
  hook.call if hook
  true
end
def pbFadeOutIn; yield; end
def setBattleRule(key); $game_temp.battle_rules["canLose"] = true if key == "canlose"; end
def pbRgssExists?(*); true; end
def check(reason)
  raise reason unless yield
end
require ARGV.fetch(0)
series = BlueJohtoEliteSeries
$flags = {}
$silver = true
$badge_count = 7
Player = Struct.new(:pokemon_party) { def party; pokemon_party; end }
$player = Player.new([Pokemon.new(2,45),Pokemon.new(3,46)])
Avatar = Struct.new(:x,:y,:direction)
$game_player = Avatar.new(8,2,8)
$game_temp = Struct.new(:in_battle,:waiting_trainer,:battle_rules).new(false,nil,{})
$PokemonGlobal = Struct.new(:partner).new(nil)
Event = Struct.new(:id,:name,:x,:y)
$game_map = Struct.new(:map_id,:events).new(900,{})
$game_self_switches = {}
$battles = []; $moves = []
$rooms = {}
gates = (0..4).map do |i|
  x,y = (i == 0 ? [8,2] : [8,1])
  $rooms[900+i] ||= {}
  $rooms[900+i][1] = Event.new(1,series::PREFIX+"GO#{i}",x,y)
  [900+i,1,[x,y],[901+i,8,10,8]]
end
(0..4).each do |i|
  $rooms[901+i] ||= {}
  $rooms[901+i][2] = Event.new(2,series::PREFIX+series::FIGHTERS[i][0],8,5)
end
$game_map.events = $rooms[900]
check("Can't register five authored gates") { series.register(gates,[2,2,2,2,2]) }
check("Seven badges opened League") { !series.enter(0) && $moves.empty? }
$badge_count = 8
check("Exact approved doorway failed to initialize") { series.enter(0) && $flags[series::KEY]["wins"] == 0 }
def face(i)
  $game_map.map_id = 901+i
  $game_map.events = $rooms[901+i]
  $game_player.x,$game_player.y,$game_player.direction = 8,6,8
end
face(0)
$hook = proc { $game_player = $game_player.dup }
check("Prompt with replacement avatar started battle") { !series.challenge(0) && $battles.empty? }
$outcome = 1
check("Will did not count") { series.challenge(0) && $flags[series::KEY]["wins"] == 1 }
face(1)
$outcome = 2
original = $game_map.events[2]
$battle_hook = proc { $game_map.events[2] = original.dup }
n = $moves.size
check("Stale defeat reset/teleported the series") do
  !series.challenge(1) && $flags[series::KEY]["wins"] == 1 && $moves.size == n &&
    $game_temp.battle_rules.empty?
end
$game_map.events[2] = original
$battle_hook = nil
check("Legitimate loss did not restart at Will") do
  !series.challenge(1) && $flags[series::KEY]["wins"] == 0 && $game_map.map_id == 901 && $moves.size == n+1
end
$outcome = 1
(0..4).each do |i|
  face(i)
  check("Expected champion series order win") { series.challenge(i) && $flags[series::KEY]["wins"] == i+1 }
end
party = series.winning_party
$player.pokemon_party[0].level = 100
check("Champion proof replaced winning party or wrote Hall state") do
  party.map(&:level) == [45,46] && series.winning_party.map(&:level) == [45,46] &&
    $flags.keys == [series::KEY] && series.champion_defeated?
end
puts "JOHTO_J18_ELITE_LOCAL_RETRY_AND_CHAMPION_SNAPSHOT_SOURCE_ONLY"
