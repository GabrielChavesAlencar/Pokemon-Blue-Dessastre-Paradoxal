# Inert read-only native status. No initialization, writes, schedule or gameplay.
module BlueJohtoPilot
  def self.regional_state; {} if $current == "JOHTO"; end
end
class BugContestState
  attr_accessor :off_limits, :running, :judging
  def pbOffLimits?(map); $queried << map; off_limits; end
  def inProgress?; running; end
  def decided?; judging; end
end
def pbBugContestState; raise "lazy state constructor must never be called"; end
def _INTL(s,*); s; end
def pbMessage(s); $messages << s; end
def check(reason); raise reason unless yield; end
require ARGV.fetch(0)
name = "Recepção original"
hex = name.unpack1("H*")
Desk = Struct.new(:id,:name,:x,:y)
Avatar = Struct.new(:x,:y,:facing) { def pbFacingEvent(*); facing; end }
desk = Desk.new(8,name,5,8)
$game_map = Struct.new(:map_id,:events).new(990,{8=>desk})
$game_player = Avatar.new(5,9,desk)
$PokemonGlobal = Struct.new(:bugContestState).new(nil)
$current = "JOHTO"
$queried = []; $messages = []
call = [990,8,5,8,5,9,hex]
check("No-receipt old callback was not refused") { !BlueJohtoBugContestReception.ask(*call[0,6]) }
different = Desk.new(8,"Outra pessoa",5,8)
$game_map.events[8] = different
$game_player.facing = different
check("Replaced same-slot actor began speaking") { !BlueJohtoBugContestReception.ask(*call) && $messages.empty? }
$game_map.events[8] = desk
$game_player.facing = desk
check("Foreign region reached reception") do
  $current = "KANTO"
  !BlueJohtoBugContestReception.ask(*call)
end
$current = "JOHTO"
check("Empty state initialized or tried to schedule contest") do
  BlueJohtoBugContestReception.ask(*call) && $PokemonGlobal.bugContestState.nil? &&
    $messages.any? { |s| s.include?("Não há sessão") }
end
live = BugContestState.new
$PokemonGlobal.bugContestState = live
live.off_limits,live.running,live.judging = true,true,false
check("Foreign native contest was claimed locally") do
  $messages.clear
  BlueJohtoBugContestReception.ask(*call) && $messages.none? { |s| s.include?("sessão do concurso em andamento") }
end
live.off_limits = false
snapshot = Marshal.dump(live)
check("Valid local status changed native state") do
  BlueJohtoBugContestReception.ask(*call) && $messages.any? { |s| s.include?("sessão do concurso em andamento") } &&
    Marshal.dump(live) == snapshot && $PokemonGlobal.bugContestState.equal?(live) && $queried.uniq == [990]
end
puts "JOHTO_J20D_CONTEST_RECEPTION_AUTHORED_NOTICE_ONLY"
