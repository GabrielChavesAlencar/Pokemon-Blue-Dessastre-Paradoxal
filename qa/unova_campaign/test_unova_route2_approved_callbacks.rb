# Load the exact staged callbacks with no engine, battles or saves.
class Spriteset_Map; end
class Battle
  class Scene; end
end
load ARGV.fetch(0)
Map=Struct.new(:map_id)
Person=Struct.new(:x,:y,:dir,:has_running_shoes)
def need(value)
  raise "Rota 2 approved callback assertion failed" unless value
end
def pbMessage(_); end
$PokemonGlobal=Object.new
state={}
$PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,state)
$game_map=Map.new(4005)
$game_player=Person.new(0,11,4,false)
$player=$game_player
need(!BlueUnovaRoute2Passage.unlocked?)
state[BlueUnovaFirstN::DONE]=true
need(BlueUnovaRoute2Passage.unlocked?)
$game_player.x=15
$game_player.y=0
need(!BlueUnovaRoute2Passage.unlocked?)
$game_map.map_id=4047
$game_player.x=22
$game_player.y=40
need(!BlueUnovaRoute2Shoes.play)
state[BlueUnovaMomXtransceiver::DONE]=true
need(BlueUnovaRoute2Shoes.play && $player.has_running_shoes)
need(!BlueUnovaRoute2Shoes.play)
need(BlueUnovaPlasmaSpeech::CUE==[14,16] && BlueUnovaFirstN::APPROACH==[16,16])
need(BlueUnovaRoute2Bianca::APPROACH==[51,4])
puts "UNOVA_APPROVED_ROUTE2_SPATIAL_CALLBACK_DOUBLES_OK"
