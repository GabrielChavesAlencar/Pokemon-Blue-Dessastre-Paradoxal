require "json"
require "digest"
require_relative "../scripts/regions/GalarNativeActionTransit"

module BlueGalarRailEngineEnvelope
  def self.sha256(b);Digest::SHA256.hexdigest(b);end
end
def need(r,msg);raise msg unless r;end
root=ARGV.fetch(0)
report=JSON.parse(File.binread(File.join(root,"receipt.json")))
raw=File.binread(File.join(root,"GalarHammerlockeRoadGate.rb"))
need(Digest::SHA256.hexdigest(raw)==report["source_sha256"]&&!report["armed"]&&report["guarded_doors"]==4,
  "wrong road source capsule")
eval(raw,TOPLEVEL_BINDING,"GalarHammerlockeRoadGate.rb",1)
module EventHandlers
  @hooks={}
  def self.add(e,k,fn);@hooks[[e,k]]=fn;end
  def self.fire(e,*args);@hooks.each{|(x,_),f|f.call(*args) if e==x};end
end
Map=Struct.new(:map_id,:events)
class Scene_Map
  def transfer_player
    hit=[$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction]
    before=Map.new(0,{})
    EventHandlers.fire(:on_leave_map,hit[0],before)
    before.map_id=hit[0]
    $game_map=before
    $game_player.x,$game_player.y,$game_player.direction=hit[1,3]
    $game_temp.player_transferring=false
    true
  end
end
Actor=Struct.new(:id,:map_id,:name,:trigger,:x,:y,:list)
Interpreter=Struct.new(:actor) do
  def get_self;actor;end
  def running?;true;end
end
$player=Struct.new(:id).new(88)
$PokemonGlobal=Object.new
real=$PokemonGlobal
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new
$game_temp=Struct.new(:in_battle,:player_transferring,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction).new(false,false)
$scene=Scene_Map.new;$map_factory=Object.new
rows=report["positions"].to_h{|k,r|[k.to_sym,r.transform_keys(&:to_sym)]}
pins=report["map_hashes"].to_h{|k,r|[k.to_i,r["after"]]}
vault=false;opal=false;fire=false
need(BlueGalarNativeActionTransit.configure!(scope: :ceremony,cohort:report["cohort"],
  verify:->(*){false},accepted:->(*){false})&&BlueGalarNativeActionTransit.install!,"observer fixture not available")
need(BlueGalarHammerlockeRoadGate.mount!(cohort:report["cohort"],rows:rows,pins:pins,
  owner:-> {[$PokemonGlobal,$player,$player.id,72]},qualified:->(r){r[0].equal?(real)&&fire},
  vault:->(meta){meta.equal?(real)&&vault},opal:->(meta){meta.equal?(real)&&opal},
  attest:->(m,mid,p){m&&m.map_id==mid&&pins[mid]==p},isolated:-> {true}),"wrong sealed gate source")
host=BlueGalarHammerlockeRoadGate.active
entry=->(key){
  c=rows.fetch(key)
  e=Actor.new(c[:id],c[:map],"GALAR_HAMMERLOCKE_ROADS_"+key.to_s.upcase,0,*c[:cap],[])
  $game_map=Map.new(c[:map],{e.id=>e})
  $game_player.x,$game_player.y,$game_player.direction=[*c[:stand],c[:face]]
  i=Interpreter.new(e);i.instance_variable_set(:@list,e.list);$game_system.map_interpreter=i
  i
}
cross=->(key){
  need(host.authorize!(key,entry.call(key)),"approved transfer refused: "+key.to_s)
  $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=rows[key][:target]
  $game_temp.player_transferring=true
  $scene.transfer_player
  need([$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==rows[key][:target],
    "wrong native arrival")
}
need(!host.authorize!(:city_west,entry.call(:city_west)),"accepted entrant without Fire Badge")
fire=true
need(!host.authorize!(:city_west,entry.call(:city_west)),"opened Route 6 before Sonia")
need(!host.authorize!(:city_east,entry.call(:city_east)),"opened Route 7 before Opal")
need(!host.authorize!(:route6_east,entry.call(:route6_east)),"return accepted without certified outbound")
vault=true
cross.call(:city_west);cross.call(:route6_east)
need(!host.authorize!(:city_east,entry.call(:city_east)),"Route 6 authorization leaked east")
opal=true
cross.call(:city_east);cross.call(:route7_west)
$PokemonGlobal=Object.new
need(!host.authorize!(:route7_west,entry.call(:route7_west)),"other owner inherited a crossing")
puts "MAPID_GALAR_G04_HAMMERLOCKE_ROADS_SOURCE_FIXTURE_OK reciprocal=4 vault=true opal=true same_owner=true native=false"
