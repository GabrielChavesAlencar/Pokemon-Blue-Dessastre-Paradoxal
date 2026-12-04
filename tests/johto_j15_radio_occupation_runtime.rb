# Source-only mode with inert map factory/scene callbacks.
module BlueJohtoPilot
  def self.regional_state; $region == "JOHTO" ? {} : nil; end
  def self.progress; $flags; end
end
module BlueJohtoElmRelay
  def self.handoff_delivered?; $relay == true; end
end
module EventHandlers
  def self.add(*); end
end
class Scene_Map; end
Room = Struct.new(:map_id,:events)
Avatar = Struct.new(:x,:y,:direction)
Event = Struct.new(:name,:refreshed) { def refresh; self.refreshed += 1; end }
Pending = Struct.new(:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction)
def pbRgssExists?(*); true; end
def _INTL(s,*); s; end
def pbMessage(*); end
def check(reason)
  raise reason unless yield
end
require ARGV.fetch(0)
radio = BlueJohtoRadioOccupation
city = {"LOOKOUT"=>1,"PATROL"=>2}
lobby = {"QUIZ"=>1,"TERMINAL"=>2,"RULES"=>3,"UPPER_GUARD"=>4}
check("Rejected known source scope") { radio.register(990,[3,4],[8,9,2],city,lobby) }
$flags = {"ilex_passed"=>true}
$region = "JOHTO"
$game_self_switches = {}
scene = Scene_Map.new
map_events = lobby.to_h { |name,id| [id,Event.new(radio.event_name(name),0)] }
map_events[9] = Event.new("OUTWARD_NATIVE_RETURN",0)
original = Avatar.new(3,4,8)
$game_player = original
$game_map = Room.new(990,map_events)
$game_temp = Pending.new(990,8,9,2)
entry = radio::ENTRY
def claim(radio, old, original)
  original.x,original.y,original.direction = 3,4,8
  $game_player = original
  radio.note_entry(old)
  original.x,original.y,original.direction = 8,9,2
end
claim(radio,604,original)
check("Cold reception could mark entry") { !radio.confirm_entry(scene,true) && !$flags.key?(entry) }
$relay = true
claim(radio,608,original)
check("Foreign door marked entry") { !radio.confirm_entry(scene,true) && !$flags.key?(entry) }
$game_temp.player_new_direction = 2.0
claim(radio,604,original)
check("Float staging data counted as exact native transfer") { !radio.confirm_entry(scene,true) && !$flags.key?(entry) }
$game_temp.player_new_direction = 2
claim(radio,604,original)
$game_player = original.dup
check("A replacement player collected stale lobby receipt") { !radio.confirm_entry(scene,true) && !$flags.key?(entry) }
claim(radio,604,original)
$flags = $flags.dup
check("Another save profile collected stale lobby receipt") { !radio.confirm_entry(scene,true) && !$flags.key?(entry) }
claim(radio,604,original)
original.x = 7
check("Approximate landing was recorded") { !radio.confirm_entry(scene,true) && !$flags.key?(entry) }
claim(radio,604,original)
check("A spriteset-only change authored a receipt") do
  !radio.confirm_entry(scene,false) && !radio.confirm_entry(scene,true) && !$flags.key?(entry)
end
claim(radio,604,original)
check("Exact active owner transfer did not enter lobby") do
  radio.reconcile(scene,true) && radio.native_lobby_entered? && $flags[entry] == true &&
    $game_self_switches.keys.sort == [[990,1,"A"],[990,2,"A"],[990,3,"A"],[990,4,"A"]] &&
    lobby.values.all? { |id| map_events[id].refreshed == 1 } && map_events[9].refreshed == 0
end
$flags[radio::CLEARED] = true
check("Clearance didn't restore exact known lobby pages") do
  radio.reconcile(scene,true) && !radio.active? && $game_self_switches.values.all? { |v| v == false } &&
    lobby.values.all? { |id| map_events[id].refreshed == 2 } && map_events[9].refreshed == 0
end
puts "JOHTO_J15_RADIO_OCCUPATION_MAP_BOUND_ENTRY_SOURCE_ONLY"
