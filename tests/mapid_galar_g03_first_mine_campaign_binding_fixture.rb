# Source-only fixture. Does not launch any game, mount an installer or read saves.
require "digest"
require_relative "../scripts/regions/GalarNativeActionTransit"
require_relative "../scripts/regions/GalarFirstMineNative"
require_relative "../scripts/regions/GalarFirstMineStory"
require_relative "../scripts/regions/GalarFirstMineCampaignBinding"
module BlueGalarRailEngineEnvelope
  def self.sha256(text);Digest::SHA256.hexdigest(text);end
end
def need(cond,msg);raise msg unless cond;end
module EventHandlers
  @events={}
  def self.add(event,key,fn);@events[[event,key]]=fn;end
  def self.fire(event,*a);@events.each{|(e,_),f|f.call(*a) if e==event};end
end
Map=Struct.new(:map_id,:events)
class Scene_Map
  def transfer_player
    target=[$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction]
    m=Map.new(0,{})
    EventHandlers.fire(:on_leave_map,target[0],m)
    m.map_id=target[0];$game_map=m
    $game_player.x,$game_player.y,$game_player.direction=target.drop(1)
    $game_temp.player_transferring=false
    true
  end
end
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Interpreter=Struct.new(:event) do
  def get_self;event;end
  def running?;true;end
end
$player=Struct.new(:id).new(18)
$PokemonGlobal=Object.new
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new
$game_temp=Struct.new(:in_battle,:player_transferring,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction)
  .new(false,false)
$scene=Scene_Map.new
$map_factory=Object.new
native=BlueGalarFirstMineNative
pins=native::MAPS.to_h{|slot,id|[slot,Digest::SHA256.hexdigest("fixture #{id}")]}.freeze
actors={route3_sonia:[[35,17],[35,18],8],first_mine_bede:[[16,3],[16,4],8]}
stamp=Digest::SHA256.hexdigest("campaign namespace fixture")
lines=[*pins.sort.map{|k,p|[k,p].join(",")},*actors.sort.map{|k,v|[k,*v.flatten].join(",")}]
BlueGalarFirstMineCampaignBinding.send(:remove_const,:PINS)
BlueGalarFirstMineCampaignBinding.const_set(:PINS,
  {stamp=>Digest::SHA256.hexdigest("galar:first-mine:campaign:v1\n"+lines.join("\n"))}.freeze)
need(BlueGalarNativeActionTransit.configure!(scope: :ceremony,cohort:stamp,verify:->(*){false},accepted:->(*){false})&&
  BlueGalarNativeActionTransit.install!,"fixture observer")
real_owner=$PokemonGlobal
hop=false
authored=false
attempt=->(trainer,roster,who,_){
  next nil unless authored
  {trainer:trainer,roster:roster,player:who[1],stock_result:1,from_native_battle:true}
}
need(BlueGalarFirstMineCampaignBinding.mount!(revision:stamp,maps:pins,actors:actors,
  isolated:-> {true},attest:->(m,id,p){m.equal?($game_map)&&native::MAPS.any?{|key,mid|id==mid&&pins[key]==p}},
  starter:->(meta){{owner_id:18,personal_id:810} if meta.equal?(real_owner)},
  hop_won:->(meta){hop&&real_owner.equal?(meta)},battle:attempt,rope_item: :ESCAPEROPE,
  rope_authorize:->(*){false},rope_travel:->(*){false})==true,"mount read-only fixture")
position=->(key,actor=false){
  role,eid,at,stand,face=if actor
    [*native::ACTORS.fetch(key),*actors.fetch(key)]
  else
    native::DOORS.fetch(key)
  end
  map=native::MAPS.fetch(role)
  $game_player.x,$game_player.y,$game_player.direction=[*stand,face]
  e=Actor.new(eid,map,"GALAR_G03_"+key.to_s.upcase,*at,0,[])
  $game_map=Map.new(map,{eid=>e})
  i=Interpreter.new(e);i.instance_variable_set(:@list,e.list)
  $game_system.map_interpreter=i
  i
}
walk=->(key,allowed){
  i=position.call(key)
  need(!!native.authorize(key,i)==allowed,"unexpected gate result #{key}")
  next unless allowed
  peer=native::DOORS.fetch(native::DOORS.fetch(key)[5])
  expected=[native::MAPS.fetch(peer[0]),*peer[3],native::FACING.fetch(peer[4])]
  $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=expected
  $game_temp.player_transferring=true
  $scene.transfer_player
  need([$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==expected,"wrong native transfer stand")
}
walk.call(:motostoke_to_r03,false)
hop=true
walk.call(:r03_to_mine,false)
walk.call(:motostoke_to_r03,true)
walk.call(:r03_to_mine,true)
walk.call(:mine_to_r04,false)
need(!native.talk(:first_mine_bede,position.call(:first_mine_bede,true)),"unwitnessed Bede win")
authored=true
need(native.talk(:first_mine_bede,position.call(:first_mine_bede,true)),"real-battle receipt shape refused")
walk.call(:mine_to_r04,true)
walk.call(:r04_to_turffield,true)
$PokemonGlobal=Object.new
walk.call(:r04_to_mine,false)
puts "MAPID_GALAR_G03_FIRST_MINE_CAMPAIGN_BINDING_FIXTURE_OK west=true mine=true bede_required=true turffield=true native=false"
