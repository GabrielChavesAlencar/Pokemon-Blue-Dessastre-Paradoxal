require_relative "../../scripts/regions/GalarWyndonRoadWitness"
M=BlueGalarWyndonRoadWitness
Actor=Struct.new(:map_id,:id,:name,:x,:y,:trigger,:list)
Scene=Struct.new(:map_interpreter)
Avatar=Struct.new(:x,:y,:direction)
Player=Struct.new(:id)
Temp=Struct.new(:in_battle,:player_transferring)
Map=Struct.new(:map_id,:events)
class Interpreter
  def initialize(a);@actor=a;@list=a.list;end
  def running?;true;end
  def get_self;@actor;end
end
def ck(ok);raise "Wyndon road should remain held against unverified state" unless ok;end
$PokemonGlobal=Object.new
$player=Player.new(10)
$game_temp=Temp.new(false,false)
genuine=false;returned=false;valid=true
owner=-> {[$PokemonGlobal,$player,10,25]}
pins={7020=>"route",7010=>"city"}
c=M.const_get(:Witness).new(pins,owner,->(_){genuine},->(_){returned},-> {true},
  ->(kind,obj,proof){valid && (kind==:map_digest ? pins[obj.map_id]==proof : obj[:owner]==10&&proof.last==25)})
M::PORTS.each do |key,p|
  $game_player=Avatar.new(*p[3])
  a=Actor.new(p[0],p[1],"GALAR_WYNDON_ROAD_"+key.to_s.upcase,*p[2],0,[])
  i=Interpreter.new(a)
  $game_system=Scene.new(i)
  $game_map=Map.new(p[0],{p[1]=>a})
  ck(M.offer(key,i).nil?)
  genuine=false
  ck(c.offer(key,i).nil?)
  genuine=true;returned=false
  ck(c.offer(key,i).nil?) if key==:wyndon_to_route
  returned=true
  ck(c.offer(key,i)[:arrival]==p[4] && $game_map.map_id==p[0])
  clone=Interpreter.new(a)
  ck(c.offer(key,clone).nil?)
  $game_temp.player_transferring=true
  ck(c.offer(key,i).nil?)
  $game_temp.player_transferring=false
  valid=false
  ck(c.offer(key,i).nil?)
  valid=true
end
ck(!M.install!(cohort:"unsealed",source_pins:pins,owner:owner,white_hill:->(_){true},
  entered_wyndon:->(_){true},under_scratch:->{true},verify:->(*){true}))
puts "MAPID_GALAR_G06_WYNDON_ROAD_WITNESS_SOURCE_OK held_intents=2 train_unlocks=0 native=false"
