require "json"
require File.expand_path(ARGV.fetch(0))
r=JSON.parse(File.binread(ARGV.fetch(1)))
p=r.fetch("scope").to_h{|k,v|[k.to_sym,v.transform_keys(&:to_sym)]}
M=BlueGalarFinaleContacts
F=Struct.new(:next_event,:observed) do
  def observe(stage,w);observed<<[stage,w];true;end
end
A=Struct.new(:map_id,:id,:name,:character_name,:trigger,:x,:y,:list)
ActorMap=Struct.new(:map_id,:events)
Avatar=Struct.new(:x,:y,:direction)
class IndexInterpreter
  def initialize(e);@event=e;@list=e.list;end
  def running?;true;end
  def get_self;@event;end
end
def ck(b);raise "indexed scope proof did not fail closed" unless b;end
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(12)
$game_temp=Struct.new(:in_battle,:player_transferring).new(false,false)
ledger=F.new(:semifinal_marnie,[])
auth=true
args={cohort:r.fetch("cohort"),roles:p,catalog_sha:r.fetch("catalog_sha"),finale:ledger,
  owner:-> {[$PokemonGlobal,$player,12,8]},verify_map:->(map,id,dig){auth&&map.equal?($game_map)&&map.map_id==id&&dig==p.values.find{|v|v[:map]==id}[:sha256]},
  scene_driver:->(_role,_stage,_i,_who){ {from_test_fixture:true} },isolated:-> {true}}
ck(!M.publish_indexed!(**args.merge(catalog_sha:"0"*64)))
ck(!M.publish_indexed!(**args.merge(roles:p.merge(oleana:p.fetch(:wyndon_cup)))))
ck(M.publish_indexed!(**args))
p.each do |key,q|
  e=A.new(q[:map],q[:id],"GALAR_G06_FINALE_"+key.to_s.upcase,q[:sprite],0,*q[:xy],[])
  i=IndexInterpreter.new(e)
  $game_system=Struct.new(:map_interpreter).new(i)
  $game_map=ActorMap.new(q[:map],{q[:id]=>e})
  $game_player=Avatar.new(*q[:stand],q[:face])
  ledger.next_event=:tower_elevator
  ck(!M.offer(key,i)&&!M.offer(:rose_lift,i))
  ledger.next_event=(key==:wyndon_cup ? :semifinal_marnie : :chairman_rose)
  auth=false
  ck(!M.offer(key,i))
  auth=true
  ck(M.offer(key,i))
  e.name="Wrong page"
  ck(!M.offer(key,i))
end
ck(ledger.observed.length==2)
puts "MAPID_GALAR_G06_FINALE_INDEXED_SEAL_FIXTURE_OK scopes=2 rejects_unknown_tower=true native=false"
