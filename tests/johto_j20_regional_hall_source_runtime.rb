# Exact authored regional Hall wrapper, no files or slot reads/writes.
module BlueJohtoTohjoFalls
  def self.mid?(x); x.is_a?(Integer) && x > 0; end
end
module BlueJohtoPilot
  def self.regional_state; $region == "JOHTO" ? {} : nil; end
  def self.progress; $flags; end
end
Pokemon = Struct.new(:personalID,:species,:form,:level,:name)
module BlueJohtoEliteSeries
  def self.champion_defeated?; $flags["series"]["wins"] == 5; end
  def self.receipt(local); local["series"]; end
  def self.winning_party; party_snapshot($winner); end
  def self.party_identity(party); party&.map(&:personalID); end
  def self.party_snapshot(party); Marshal.load(Marshal.dump(party)); end
end
module BlueRegionTravel
  def self.move_to(goal)
    $moves << goal.dup
    $game_map.map_id,$game_player.x,$game_player.y,$game_player.direction = goal
    $game_map.events = {2=>$recorder}
  end
end
module SaveData
  def self.save_to_file(*); raise "attempted file write"; end
  def self.get_data_from_file(*); raise "attempted file read"; end
end
class HallOfFame_Scene
  def initialize; @hallEntry = []; end
  def saveHallEntry; $native_global_calls += 1; end
  def writeTrainerData; end
  def writeWelcome; end
  def pbStartSceneEntry
    saveHallEntry
    $presented = @hallEntry
  end
end
class HallOfFameScreen
  def initialize(scene); @scene = scene; end
  def pbStartScreenEntry; @scene.pbStartSceneEntry; end
end
def pbResolveBitmap(asset)
  $lookups << asset
  !$missing_asset
end
def pbFadeOutIn
  hook,$fade_hook = $fade_hook,nil
  hook.call if hook
  yield
end
def pbRgssExists?(*); true; end
def _INTL(s,*); s; end
def pbMessage(message); $messages << message; end
def pbConfirmMessage(*); raise "blocked slot must not prompt"; end
def check(reason)
  raise reason unless yield
end
require ARGV.fetch(0)
hall = BlueJohtoRegionalHall
$flags = {"series"=>{"wins"=>4,"tier"=>"master"}}
$winner = [Pokemon.new(1,:BULBASAUR,0,55,"Verdinho"),Pokemon.new(2,:PIKACHU,0,51,"Raio")]
$region = "JOHTO"
$moves = []; $messages = []; $lookups = []
$native_global_calls = 0
Event = Struct.new(:name,:x,:y)
door = Event.new(hall::PREFIX+"DOOR",8,2)
$recorder = Event.new(hall::PREFIX+"RECORDER",7,3)
$game_map = Struct.new(:map_id,:events).new(990,{1=>door})
$game_player = Struct.new(:x,:y,:direction).new(8,2,8)
check("Unregistered exact Hall source") { hall.register(990,991,1,2) }
check("Elite without Lance could enter Hall") { !hall.enter && $moves.empty? }
$flags["series"]["wins"] = 5
$fade_hook = proc { $game_map.events[1] = door.dup }
check("Same-named portal substitution transported") { !hall.enter && $moves.empty? }
$game_map.events[1] = door
$fade_hook = proc { $flags["series"] = $flags["series"].dup }
check("Changed champion receipt transported") { !hall.enter && $moves.empty? }
$fade_hook = proc { $game_player = $game_player.dup }
check("Changed avatar transported") { !hall.enter && $moves.empty? }
check("Approved Champion doorway didn't reach authored Hall") { hall.enter && $moves == [[991,7,8,8]] }
$game_player.y = 4
check("No confirmed slot should not record or present") do
  !hall.record && !$flags.key?(hall::KEY) && !$presented &&
    $messages.any? { |m| m.include?("não pode confirmar") } && $native_global_calls == 0
end
$missing_asset = true
check("Missing visual assets called native Hall presentation") { !hall.present($winner) && !$presented }
$missing_asset = false
check("Isolated callback did not preserve cloned winner or mutated global Hall") do
  hall.present($winner) && hall.team_signature($presented) == hall.team_signature($winner) &&
    $presented.none? { |mon| $winner.any? { |old| mon.equal?(old) } } && $native_global_calls == 0 &&
    !$flags.key?(hall::KEY)
end
puts "JOHTO_J18_J20_REGIONAL_HALL_SOURCE_SLOT_CLOSED"
