require_relative "un02_bianca_scene"
require_relative "un02_route2_shoes"
module BlueUnovaFirstN
  DONE = "N"
end
module BlueUnovaMomXtransceiver
  DONE = "XTRANSCEIVER"
end
class ShoesQaPlayer
  attr_reader :has_running_shoes, :grants
  def initialize(active)
    @has_running_shoes = active
    @grants = 0
  end
  def has_running_shoes=(active)
    @grants += 1
    @has_running_shoes = active
  end
end
def BlueUnovaRoute2Shoes.pbMessage(line)
  raise "reentered the active event" if play
  raise "message failed" if $fail_message
  $shown << line
end
def verify(condition, explanation)
  raise explanation unless condition
end
cue = BlueUnovaRoute2Shoes
progress = {BlueUnovaFirstN::DONE => true, BlueUnovaMomXtransceiver::DONE => true}
$PokemonGlobal = Object.new
$PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue, progress)
$PokemonGlobal.instance_variable_set(:@blue_unova_opening_qa, {"canal" => true})
$game_map = Struct.new(:map_id).new(4005)
$game_player = Struct.new(:x, :y).new(*cue::CUE)
$PokemonSystem = Struct.new(:runstyle).new(0)
$shown = []
$player = ShoesQaPlayer.new(false)
verify(!cue.play && $shown.empty?, "granted in Accumula")
$game_map.map_id = 4047
$game_player.y = 32
verify(!cue.play, "granted away from trigger")
$game_player.y = 31
progress[BlueUnovaFirstN::DONE] = false
verify(!cue.play, "granted before an N victory")
progress[BlueUnovaFirstN::DONE] = true
progress.delete(BlueUnovaMomXtransceiver::DONE)
verify(!cue.play && $shown.empty? && $player.grants == 0, "early activation without Xtransceiver")
progress[BlueUnovaMomXtransceiver::DONE] = true
$fail_message = true
begin
  cue.play
  raise "missing error on message failure"
rescue RuntimeError => e
  raise unless e.message == "message failed"
end
verify($player.grants == 0 && !progress.key?(cue::DONE), "failure recorded the gift")
$fail_message = false
verify(cue.play && $player.has_running_shoes && $player.grants == 1 && $shown == [cue::GIFT],
       "first arrival did not grant exactly once")
verify(!cue.play && $PokemonSystem.runstyle == 0, "repeated or changed preferred run mode")
$PokemonGlobal, $player = Marshal.load(Marshal.dump([$PokemonGlobal, $player]))
verify(!cue.play && $player.has_running_shoes && $shown.size == 1, "repeated after simulated reload")
verify($PokemonGlobal.instance_variable_get(:@blue_unova_opening_qa) == {"canal" => true}, "changed Canal")
verify(BlueUnovaBiancaScene.progress == progress.merge(cue::DONE => true), "changed unrelated flags")

BlueUnovaBiancaScene.progress.delete(cue::DONE)
$player = ShoesQaPlayer.new(true)
$PokemonSystem.runstyle = 1
verify(cue.play && $player.grants == 0 && $PokemonSystem.runstyle == 1 && $shown.last == cue::ALREADY,
       "changed an already running player")
verify(!cue.play && $shown.size == 2 && BlueUnovaBiancaScene.progress[cue::DONE] == true,
       "did not register already-runs case once")
puts "UNOVA_UN02_ROUTE2_RUNNING_SHOES_SOURCE_ONLY"
