# Static source gate check; no Game.exe, event execution, battles, or saves.
class Spriteset_Map; end
module BlueRegions
  def self.local_achievements(state,region); state.fetch("achievements").fetch(region); end
end
load ARGV.fetch(0)
def need(x); raise "Route 3 source gate contract failed" unless x; end
$game_map=Struct.new(:map_id).new(4048)
$game_player=Struct.new(:x,:y).new(7,47)
state={"version"=>1,"current"=>"UNOVA","achievements"=>{"UNOVA"=>[]},"field_events"=>{"UNOVA"=>[]}}
$PokemonGlobal=Struct.new(:blue_regions).new(state)
need(!BlueUnovaRoute3NacreneGate.open?)
state["achievements"]["UNOVA"]=["TRIO"]
state["field_events"]["UNOVA"]=BlueUnovaWellspringReturn::REQUIRED.dup
need(!BlueUnovaRoute3NacreneGate.open?)
state["field_events"]["UNOVA"]<<BlueUnovaWellspringReturn::DONE
need(BlueUnovaRoute3NacreneGate.open?)
$game_player.x,$game_player.y=0,17
need(!BlueUnovaRoute3NacreneGate.open?)
need(BlueUnovaRoute3Cheren::STAND==[42,16])
need(BlueUnovaWellspringReturn::STAND==[12,46])
puts "UNOVA_ROUTE3_NACRENE_GATE_SOURCE_CONTRACT_OK"
