# Ruby fixture for held story proof; positions here are synthetic and never shipped.
require_relative "../../scripts/regions/GalarRoute9HeldContacts"
require "digest"
m=BlueGalarRoute9WaterStory
h=BlueGalarRoute9HeldContacts
def ck(x);raise "Route 9 held contact accepted a forged or out-of-order proof" unless x;end
actor=Struct.new(:id,:name,:map_id,:x,:y,:trigger,:list)
interpreter=Class.new do
  def reset(actor,list=actor.list);@actor,@list=actor,list;self;end
  def get_self;@actor;end
  def running?;true;end
end.new
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(31)
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new(interpreter)
$game_temp=Struct.new(:in_battle,:player_transferring).new(false,false)
$game_map=Struct.new(:map_id,:events).new(7019,{})
orig_owner=$PokemonGlobal
contacts={yell_win:[101,4,5,4,6,8],doctor:[102,5,5,5,6,8],marnie_win:[103,6,5,6,6,8]}
contacts.each do |key,z|
  $game_map.events[z[0]]=actor.new(z[0],h::NAMES[key],7019,z[1],z[2],0,[1])
end
face=lambda{|k| id,_,_,x,y,d=contacts[k];$game_player.x=x;$game_player.y=y;$game_player.direction=d
  interpreter.reset($game_map.events[id])
}
owner=-> {[$PokemonGlobal,$player,$player.id,74]}
allow=true;bike=true;prior=false;tries=0;visits=0;status=2;switch=false;finish=false
base="a"*64
digest=Digest::SHA256.hexdigest(["galar:route9:held-contacts:v1","7019",base,*h::KINDS.map{|k|[k,*contacts[k]].join(",")}].join("\n"))
story=m.bind(owner:owner,land_bike:->(_){bike},circhester_done:->(_){prior},
  attest:->(k,r,_) {r[:source_digest]==digest&&contacts[k]&&r[:contact_id]==contacts[k][0]},
  water_cell:->(*){false})
args={cohort:"fixture",map_sha:base,contacts:contacts,story:story,owner:owner,land_bike:->(_){bike},
  verify:->(_,_,_,d,_){allow&&d==digest},
  scene:->(*){visits+=1;finish ? :doctor_completed : :interrupted},
  outcome:->(_,key,team,*_){tries+=1;$PokemonGlobal=Object.new if switch
    {result:status,trainer:key,roster:team,native_trainer_battle:true}}}
ck(h.prepare(**args).nil?&&h::PINS.empty?)
h.send(:remove_const,:PINS);h.const_set(:PINS,{"fixture"=>[base,digest].freeze}.freeze)
ck(!h.prepare(**args.merge(map_sha:"b"*64)))
x=h.prepare(**args)
ck(x)
face.call(:yell_win)
ck(!x.offer(:yell_win,interpreter)&&tries==0)
prior=true
face.call(:marnie_win)
ck(!x.offer(:marnie_win,interpreter)&&tries==0)
face.call(:doctor)
ck(!x.offer(:doctor,interpreter)&&visits==0)
face.call(:yell_win)
ck(!x.offer(:yell_win,interpreter)&&tries==1)
status=1;switch=true
ck(!x.offer(:yell_win,interpreter)&&tries==2&&!orig_owner.instance_variable_defined?(m::KEY))
$PokemonGlobal=orig_owner;switch=false
$game_player.direction=2
ck(!x.offer(:yell_win,interpreter)&&tries==2)
face.call(:yell_win)
ck(x.offer(:yell_win,interpreter)&&tries==3)
ck(!x.offer(:yell_win,interpreter)&&tries==3)
face.call(:doctor)
ck(!x.offer(:doctor,interpreter)&&visits==1)
finish=true;bike=false
ck(!x.offer(:doctor,interpreter)&&visits==1)
bike=true
ck(x.offer(:doctor,interpreter)&&visits==2&&!x.offer(:doctor,interpreter)&&visits==2)
face.call(:marnie_win)
$game_map.map_id=7009
ck(!x.offer(:marnie_win,interpreter)&&tries==3)
$game_map.map_id=7019
ck(x.offer(:marnie_win,interpreter)&&tries==4&&!x.offer(:marnie_win,interpreter))
ck(orig_owner.instance_variable_get(m::KEY).values_at(:yell,:water,:marnie)==[true,true,true])
puts "MAPID_GALAR_G05_ROUTE9_ORDERED_LOCAL_LAND_BIKE_CONTACTS_OK wrong_save_rejected=true closed_unverified_terrain=true native=false"
