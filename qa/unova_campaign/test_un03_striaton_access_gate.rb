require "ostruct"
require_relative "un02_bianca_scene"
require_relative "un02_juniper_lab"
require_relative "un02_town_map"
require_relative "un02_route1_group"
require_relative "un02_capture_reward"
require_relative "un02_accumula_center"
require_relative "un02_plasma_speech"
require_relative "un02_n_first_battle"
require_relative "un03_route2_bianca"
require_relative "un03_striaton_access_gate"

def check(ok,msg)
  raise msg unless ok
end
gate=BlueUnovaStriatonAccess
n=BlueUnovaFirstN::DONE
b=BlueUnovaRoute2Bianca::DONE
$PokemonGlobal=Object.new
$game_map=OpenStruct.new(map_id:4047)
$game_player=OpenStruct.new(x:12,y:0,direction:8)
check(!gate.can_enter?,"no progress entered")
[
  [{},false], [{n=>true},false], [{b=>true},false],
  [{n=>true,b=>false},false], [{n=>false,b=>true},false],
  [{n=>1,b=>"true"},false], [{n=>true,b=>true},true]
].each do |record,expected|
  $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,record)
  original=Marshal.dump(record)
  check(gate.can_enter? ==expected && Marshal.dump(record)==original,"wrong advance or state mutation: #{record}")
end
$game_player.direction=2
check(!gate.can_enter?,"wrong direction entered")
$game_player.direction=8
$game_player.y=1
check(!gate.can_enter?,"interior landing immediately transfers")
$game_player.y=0
$game_map.map_id=4005
check(!gate.can_enter? && !gate.can_return?,"wrong map transfers")
$game_map.map_id=4066
$game_player.y=27
$game_player.direction=2
$PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,nil)
check(gate.can_return? && !gate.can_enter?,"escape should not depend on an older QA record")
$game_player.y=26
check(!gate.can_return?,"escape immediately re-triggers on arrival")
puts "UNOVA_UN03_ROUTE2_STRIATON_TWO_WINS_SOURCE_ONLY"
