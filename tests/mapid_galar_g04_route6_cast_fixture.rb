require_relative "../scripts/regions/GalarRoute6Story"
require_relative "../scripts/regions/GalarRoute6Cast"
Player=Struct.new(:id)
Map=Struct.new(:map_id,:events)
Hero=Struct.new(:x,:y,:direction)
Sys=Struct.new(:map_interpreter)
Temp=Struct.new(:in_battle,:player_transferring)
Actor=Struct.new(:name,:map_id,:trigger,:list)
class Interpreter
  def initialize(e);@event=e;@list=e.list;end
  def get_self;@event;end
  def running?;true;end
end
$PokemonGlobal=Object.new
$player=Player.new(8)
$game_player=Hero.new(12,6,8)
$game_temp=Temp.new(false,false)
$game_map=Map.new(7016,{})
$game_system=Sys.new(nil)
routes=BlueGalarRoute6Cast
who=-> {[$PokemonGlobal,$player,$player.id,7]}
armed=true
native=false
battle=[]
actor_attested=true
candidate=routes.prepare(owner:who,vault_done:->(_){true},armed:->{armed},
  cast_attest:->(_,m,_e,at){actor_attested&&m.equal?($game_map)&&at==[12,6,8]},
  battle_dispatch:->(key,team,_){battle<<key;{key:key,team:team,win:native}.freeze},
  battle_witness:->(key,team,r,o){r=={key:key,team:team,win:true}&&o[2]==8},dialogue:->(*_){true})
def ck(x);raise "Route 6 native Action facade failed closed incorrectly" unless x;end
choose=->(key){
  e=Actor.new("GALAR_R06_"+key.to_s.upcase,7016,0,[0])
  $game_map.events[routes::IDS.fetch(key)]=e
  $game_system.map_interpreter=Interpreter.new(e)
}
ck(routes.act!(:yell_one,choose.call(:yell_one))==:blocked&&battle.empty?)
ck(routes.publish!(candidate))
ck(routes.act!(:yell_two,choose.call(:yell_two))==:blocked&&battle.empty?)
ck(routes.act!(:yell_one,choose.call(:yell_one))==:retry&&battle==[:yell_one])
actor_attested=false
ck(routes.act!(:yell_one,choose.call(:yell_one))==:blocked&&battle.size==1)
actor_attested=true
native=true
[:yell_one,:yell_two,:hop,:opal].each{|key|ck(routes.act!(key,choose.call(key))==:progressed)}
ck(candidate.ledger.road_open?&&routes.act!(:yell_one,choose.call(:yell_one))==:blocked)
puts "MAPID_GALAR_G04_ROUTE6_CAST_ACTION_SOURCE_OK ordered=4 retry=true native=false"
