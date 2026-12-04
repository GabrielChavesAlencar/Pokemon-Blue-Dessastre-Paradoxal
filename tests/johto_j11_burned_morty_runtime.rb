# Inert authored Ecruteak actors and battle outcomes; no native game or saves.
module BlueJohtoPilot
  def self.regional_state; $record if $record["current"] == "JOHTO"; end
  def self.progress; $flags; end
  def self.starter; :CYNDAQUIL; end
  def self.rival_version; 1; end
end
module BlueRegions
  def self.local_achievements(state, region); state.fetch("badges", {}).fetch(region, []); end
  def self.award(state, region, badge)
    return false unless state["current"] == region
    (state["badges"][region] ||= []) << badge
    true
  end
end
module GameData
  module Trainer
    def self.exists?(*args); $rosters.include?(args); end
  end
  module Item
    def self.try_get(id); Struct.new(:move).new(id == :TM030 ? :SHADOWBALL : :PROTECT); end
  end
end
module BlueStory
  def self.stage; 3; end
end
module BlueRegionTravel
  def self.move_to(args)
    $map_transfers << args
    $game_map.map_id = args[0]
  end
end
module TrainerBattle
  def self.start(*args)
    $battles << args
    $battle_hook.call if $battle_hook
    $win
  end
end
Player = Struct.new(:party)
Actor = Struct.new(:name, :x, :y, :refreshes) do
  def refresh; self.refreshes += 1; end
end
Avatar = Struct.new(:x, :y, :facing_event) do
  def pbFacingEvent(*); facing_event; end
  def moveto(x, y); self.x, self.y = x, y; end
end
def _INTL(s,*); s; end
def pbMessage(*); end
def pbConfirmMessage(*); true; end
def pbFadeOutIn; yield; end
def pbReceiveItem(item)
  return false if $bag_full
  $rewards << item
  true
end
def check(reason)
  raise reason unless yield
end
ARGV.each { |p| require p }
$record = {"current"=>"JOHTO","badges"=>{"JOHTO"=>["PLAIN"]}}
$flags = {"ecruteak_visited"=>true,"burned_tower_entered"=>true}
$player = Player.new([Struct.new(:able?).new(true)])
$game_self_switches = {}; $battles = []; $map_transfers = []; $rewards = []
$game_map = Struct.new(:map_id,:events).new(990,{})
$game_player = Avatar.new(4, 2, nil)
$rosters = [[BlueJohtoBurnedTower::RIVAL,"Rival",1],[BlueJohtoMortyGym::MORTY,"Morty",1]]
$flags["burned_tower_rival_defeated"] = "false"
check("Malformed rival flag allowed descent") do
  !BlueJohtoBurnedTower.descend(990,991,9,10,8) && $map_transfers.empty?
end
$win = false
check("Rival loss recorded a win") { !BlueJohtoBurnedTower.rival(990) && $flags["burned_tower_rival_defeated"] != true }
$win = true
check("Valid rival win did not open descent") do
  BlueJohtoBurnedTower.rival(990) && BlueJohtoBurnedTower.descend(990,991,9,10,8) &&
    $map_transfers == [[991,9,10,8]]
end
raikou, entei, suicune = BlueJohtoBurnedTower::BEAST_NAMES.each_with_index.map do |name, i|
  Actor.new(name, 5 + 4*i, 2, 0)
end
$game_map.events = {1=>raikou, 2=>entei, 3=>suicune}
$game_player.facing_event = raikou.dup
check("Same-named foreign event activated awakening") { !BlueJohtoBurnedTower.awaken(991) }
$game_player.facing_event = raikou
$game_player.moveto(4,3)
check("Nonadjacent action activated awakening") { !BlueJohtoBurnedTower.awaken(991) }
$game_player.moveto(4,2)
$game_map.events[3] = Actor.new(entei.name, 13, 2, 0)
check("A duplicate beast was accepted") { !BlueJohtoBurnedTower.awaken(991) && $game_self_switches.empty? }
$game_map.events[3] = suicune
check("Real adjacent trio failed or persistent replay repeated effects") do
  BlueJohtoBurnedTower.awaken(991) && $flags["burned_tower_beasts_awakened"] == true &&
    BlueJohtoBurnedTower.awaken(991) && [raikou,entei,suicune].all? { |m| m.refreshes == 1 } &&
    $game_self_switches.keys.sort == [[991,1,"A"],[991,2,"A"],[991,3,"A"]]
end
$game_map.map_id = 992
cp = Actor.new(BlueJohtoMortyGym::CHECKPOINT, 7, 2, 0)
$game_map.events = {1=>cp}
$game_player.moveto(7,2)
check("Early lamp completion ignored missing quest") { !BlueJohtoMortyGym.finish_path(992) && !$flags.key?("ecruteak_morty_lamp_path") }
$flags["dance_theater_rocket_defeated"] = true
$flags["ecruteak_surf_rewarded"] = "false"
check("Malformed Surf flag opened Morty") { !BlueJohtoMortyGym.finish_path(992) && !BlueJohtoMortyGym.battle(992) }
$flags["ecruteak_surf_rewarded"] = true
$game_player.moveto(7,3)
check("Checkpoint could be completed remotely") { !BlueJohtoMortyGym.finish_path(992) }
$game_player.moveto(7,2)
check("Real path did not complete or pit did not reset") do
  BlueJohtoMortyGym.finish_path(992) && BlueJohtoMortyGym.return_to_start(992,7,13) &&
    !$flags.key?("ecruteak_morty_lamp_path") && [$game_player.x,$game_player.y] == [7,13]
end
$game_player.moveto(7,2)
$game_map.events[2] = cp.dup
check("Ambiguous physical checkpoint was accepted") { !BlueJohtoMortyGym.finish_path(992) }
$game_map.events.delete(2)
check("Checkpoint retry failed") { BlueJohtoMortyGym.finish_path(992) }
$win = false
check("Defeat earned Fog") { !BlueJohtoMortyGym.battle(992) && !BlueJohtoEcruteak.fog_earned? }
$win = true
$battle_hook = proc { $record["current"] = "KANTO" }
check("Foreign state applied late battle result") { !BlueJohtoMortyGym.battle(992) && !$flags.key?("ecruteak_morty_defeated") }
$battle_hook = nil
$record["current"] = "JOHTO"
$bag_full = true
check("Valid win did not award Fog or wrote unavailable TM") do
  BlueJohtoMortyGym.battle(992) && BlueJohtoEcruteak.fog_earned? && $rewards.empty?
end
$record, $flags = Marshal.load(Marshal.dump([$record,$flags]))
$bag_full = false
fought = $battles.length
check("Deferred TM repeated battle or wrong move awarded") do
  BlueJohtoMortyGym.battle(992) && !BlueJohtoMortyGym.battle(992) &&
    $rewards == [:TM030] && $battles.length == fought && $record["badges"]["JOHTO"].count("FOG") == 1
end
puts "JOHTO_J11_BURNED_ACTORS_MORTY_CHECKPOINT_SOURCE_ONLY"
