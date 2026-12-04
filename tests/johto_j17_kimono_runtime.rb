# Inert theater receipt and native battle callback modeling only.
module BlueJohtoPilot
  def self.regional_state; $region == "JOHTO" ? {} : nil; end
  def self.progress; $flags; end
end
module BlueJohtoRadioFinale
  def self.restored?; $radio; end
end
module BlueJohtoDragonsDen
  def self.earned_rising?; $rising; end
end
module BlueJohtoDanceTheater
  def self.story; true; end
end
module EventHandlers
  def self.add(*); end
end
module BlueStory
  def self.stage; $mode; end
end
module GameData
  module Trainer
    def self.try_get(*args); Struct.new(:id).new(args); end
  end
end
module TrainerBattle
  def self.start_core(*args)
    $battles << args
    $result
  end
end
class Scene_Map; end
Room = Struct.new(:map_id,:events)
Avatar = Struct.new(:x,:y,:direction)
Event = Struct.new(:id,:name,:x,:y,:refreshed) { def refresh; self.refreshed += 1; end }
Temp = Struct.new(:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction,
                  :in_battle,:waiting_trainer,:battle_rules)
def pbRgssExists?(*); true; end
def _INTL(s,*); s; end
def pbMessage(*); end
def pbConfirmMessage(*)
  hook,$hook = $hook,nil
  hook.call if hook
  true
end
def check(reason)
  raise reason unless yield
end
ARGV.each { |p| require p }
invite = BlueJohtoKimonoInvite
challenge = BlueJohtoKimonoChallenges
$region = "JOHTO"
$flags = {"dance_theater_rocket_defeated"=>true}
$radio = true
$rising = false
$game_temp = Temp.new(990,8,8,8,false,nil,{})
$game_self_switches = {}
$PokemonGlobal = Struct.new(:partner).new(nil)
$player = Struct.new(:party).new([Struct.new(:able?).new(true)])
$battles = []
original = Avatar.new(2,3,8)
host = Event.new(1,invite::HOST,9,8,0)
$game_map = Room.new(990,{1=>host})
scene = Scene_Map.new
check("Could not register theater source") { invite.register(605,990,[2,3],[8,8,8],1,[9,8]) }
def attempt(invite, actor)
  $game_player = actor
  actor.x,actor.y,actor.direction = 2,3,8
  invite.note_entry(605)
  actor.x,actor.y,actor.direction = 8,8,8
end
attempt(invite,original)
invite.stage(scene,true)
check("Missing Rising allowed entry proof") { !$flags.key?(invite::KEY) }
$rising = true
attempt(invite,original)
$game_player = original.dup
invite.stage(scene,true)
check("A stale same-position player earned entry") { !$flags.key?(invite::KEY) }
attempt(invite,original)
$game_map.events[1] = host.dup
invite.stage(scene,true)
check("A stale same-name host earned entry") { !$flags.key?(invite::KEY) }
$game_map.events[1] = host
$game_temp.player_new_direction = 8.0
attempt(invite,original)
invite.stage(scene,true)
check("A noninteger transfer earned entry") { !$flags.key?(invite::KEY) }
$game_temp.player_new_direction = 8
attempt(invite,original)
invite.stage(scene,true)
check("Exact legitimate theater entrance receipt failed") { $flags[invite::KEY] == {"arrived"=>true} }
$game_player.direction = 6
$hook = proc { $game_player = original.dup }
check("Visitor changed during acceptance") { !invite.talk && !invite.invited? }
$game_player = original
check("Exact host confirmation did not invite") { invite.talk && invite.invited? }
bindings = challenge::ORDER.each_with_index.map do |name,i|
  id,x,y = i+2, i+2, 3
  $game_map.events[id] = Event.new(id,challenge::PREFIX+name,x,y,0)
  [id,[x,y]]
end
check("Five distinct authored actor positions not registered") { challenge.register(990,bindings) && challenge.sync }
def face(index)
  $game_player.x,$game_player.y,$game_player.direction = index+2,4,8
end
$mode = 3
face(1)
check("Wrong battle order started second warrior") { !challenge.talk(1) && $battles.empty? }
face(0)
$result = true
check("Boolean engine result advanced receipt") { !challenge.talk(0) && !$flags.key?(challenge::KEY) }
$result = 1
check("Correct native outcome didn't save first Master win") { challenge.talk(0) && $flags[challenge::KEY] == {"tier"=>"master","wins"=>1} }
face(1)
$mode = 2
check("Difficulty switch continued the existing streak") { !challenge.talk(1) && $battles.length == 2 }
$mode = 3
$result = 2
check("Losing the next fight raised wins") { !challenge.talk(1) && $flags[challenge::KEY]["wins"] == 1 }
$result = 1
(1..4).each do |index|
  face(index)
  check("Exact numbered actor wouldn't advance") { challenge.talk(index) }
end
$flags = Marshal.load(Marshal.dump($flags))
n = $battles.size
check("Five wins didn't persist or permitted duplicate battle") do
  challenge.complete? && challenge.completion_tier == "master" && challenge.talk(4) &&
    $battles.size == n && $battles.all? { |args| args[2] == 1 }
end
puts "JOHTO_J17_KIMONO_EXACT_INVITE_AND_FIVE_WINS_SOURCE_ONLY"
