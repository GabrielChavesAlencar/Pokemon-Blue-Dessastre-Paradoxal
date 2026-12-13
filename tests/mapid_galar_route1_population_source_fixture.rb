require_relative "../scripts/regions/GalarRoute1EncounterSource"
require_relative "../scripts/regions/GalarRoute1VisiblePopulation"
def ck(v); raise "Route1 field population contract failed" unless v; end
grass=[8,11,10,13].each_with_index.flat_map{|n,i| (2...(2+n)).map{|x|[x,2+i*4]}}
class FixtureMap
  attr_accessor :grass,:trapped,:map_id
  attr_reader :events
  def initialize(g); @grass=g;@map_id=7011;@events={}; end
  def terrain_tag(x,y); Struct.new(:id).new(@grass.include?([x,y]) ? :TallGrass : :None); end
  def passable?(*_); !@trapped; end
end
$game_map=FixtureMap.new(grass)
$game_player=Struct.new(:x,:y,:direction).new(3,3,8)
$player=Object.new
$PokemonGlobal=Object.new
p=BlueGalarRoute1VisiblePopulation.build(grass)
ck(p && !BlueGalarRoute1VisiblePopulation.build(grass.dup.push([0,0])))
step={map:$game_map,actor:$game_player,trainer:$player,meta:$PokemonGlobal,
      from:[3,4].freeze,to:[3,3].freeze,repel:false}.freeze
first=p.call(:propose,step)
ck(first && first[:at]==[3,2] && p.call(:authenticate,step,first))
ck(!p.call(:authenticate,step,first.merge(at:[3,4])))
ck(p.call(:placed,step,first) && !p.call(:propose,step))
ck(p.call(:map_entered) && p.call(:propose,step)==first)
$game_map.trapped=true
ck(!p.call(:propose,step))
$game_map.trapped=false
blocker=Object.new
def blocker.through; false; end
def blocker.at_coordinate?(*xy); xy==[3,2]; end
$game_map.events[640]=blocker
ck(!p.call(:propose,step))
$game_map.events.clear
$game_map.map_id=347
ck(!p.call(:propose,step))
puts "MAPID_GALAR_G01B_ROUTE1_VISIBLE_FIELD_POPULATION_SOURCE_OK native=false installer=false"
