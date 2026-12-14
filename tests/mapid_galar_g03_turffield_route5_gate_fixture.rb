require "digest"
require "json"
require_relative "../scripts/regions/GalarNativeActionTransit"
require_relative "../scripts/regions/GalarRoute5Story"
module BlueRegions
  def self.snapshot;{"current"=>"GALAR"};end
end
module EventHandlers
  @hooks={}
  def self.add(event,id,fn);@hooks[[event,id]]=fn;end
  def self.fire(event,*args);@hooks.each{|(e,_),fn|fn.call(*args) if e==event};end
end
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:id,:map_id,:name,:trigger,:x,:y,:list)
Interpreter=Struct.new(:actor) do
  def get_self;actor;end
  def running?;true;end
end
class Scene_Map
  def transfer_player
    hit=[$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction]
    origin=Map.new(0,{})
    EventHandlers.fire(:on_leave_map,hit[0],origin)
    origin.map_id=hit[0]
    $game_map=origin
    $game_player.x,$game_player.y,$game_player.direction=hit[1,3]
    $game_temp.player_transferring=false
    true
  end
end
def check(ok,msg);raise msg unless ok;end
def sha(raw);Digest::SHA256.hexdigest(raw);end
root=ARGV.fetch(0)
source=File.binread(File.join(root,"GalarTurffieldRoute5Gate.rb"))
receipt=JSON.parse(File.binread(File.join(root,"receipt.json")))
check(receipt.values_at("native","armed","installer")==[false,false,false]&&sha(source)==receipt["gate_sha256"],"bad sealed input")
eval(source,TOPLEVEL_BINDING,"GalarTurffieldRoute5Gate.rb",1)
rows=receipt.fetch("doors")
pins=rows.values.to_h{|r|[r["map"],r["after"]]}
pins.each{|mid,h|check(sha(File.binread(File.join(root,"Map#{mid}.candidate.rxdata")))==h,"wrong signed map")}
$PokemonGlobal=Object.new
real=$PokemonGlobal
$player=Struct.new(:id).new(99)
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new
$game_temp=Struct.new(:in_battle,:player_transferring,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction).new(false,false)
$scene=Scene_Map.new
$map_factory=Object.new
badge=false
honor=true
owner=-> {[$PokemonGlobal,$player,$player.id,12345]}
ledger=BlueGalarRoute5Story.bind(owner:-> {owner.call+[:GROOKEY]},
  grass_badge:->(o){o.first.equal?(real)&&badge},verify_contact:->(key,_,_){[:enter,:leave].include?(key)},
  bike_status:->(*){:absent},grant_land:->(*){false},bag:->(*){nil})
check(BlueGalarNativeActionTransit.configure!(scope: :ceremony,cohort:receipt["cohort"],
  verify:->(*){false},accepted:->(*){false})&&BlueGalarNativeActionTransit.install!,"observer not installed")
guard=BlueGalarTurffieldRoute5Gate.prepare(cohort:receipt["cohort"],owner:owner,route5:ledger,
  attest:->(m,mid,h){honor&&m.map_id==mid&&pins[mid]==h},is_isolated:->{true})
check(BlueGalarTurffieldRoute5Gate.publish!(guard),"could not bind exact gate")
page=->(key){
  r=rows.fetch(key.to_s)
  a=Actor.new(r["action"],r["map"],"GALAR_FIELD_ROAD_"+key.to_s.upcase,0,*r["cap"],[])
  $game_map=Map.new(r["map"],{a.id=>a})
  $game_player.x,$game_player.y,$game_player.direction=[*r["stand"],r["face"]]
  i=Interpreter.new(a)
  i.instance_variable_set(:@list,a.list)
  $game_system.map_interpreter=i
}
travel=->(key){
  i=page.call(key)
  check(BlueGalarTurffieldRoute5Gate.authorize!(key,i),"signed path refused")
  # Duplicate arm must not erase the accepted witness before Command201.
  check(!BlueGalarTurffieldRoute5Gate.authorize!(key,i),"duplicate arm passed")
  dest=rows[key.to_s]["target"]
  $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=dest
  $game_temp.player_transferring=true
  $scene.transfer_player
  check([$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==dest&&
    guard.instance_variable_get(:@ticket).nil?,"arrival differs or signed receipt was not consumed")
}
east=:turffield_to_route5
west=:route5_to_turffield
check(!BlueGalarTurffieldRoute5Gate.authorize!(east,page.call(east)),"crossed without Grass Badge")
badge=true
i=page.call(east)
i.actor.x-=1
check(!BlueGalarTurffieldRoute5Gate.authorize!(east,i),"wrong Action position accepted")
i=page.call(east)
honor=false
check(!BlueGalarTurffieldRoute5Gate.authorize!(east,i),"wrong map signature accepted")
honor=true
travel.call(east)
travel.call(west)
travel.call(east)
$PokemonGlobal=Object.new
check(!BlueGalarTurffieldRoute5Gate.authorize!(west,page.call(west)),"other owner borrowed Grass Badge")
check(!real.instance_variable_defined?(BlueGalarRoute5Story::KEY),"physical return wrote storyline or save")
puts "MAPID_GALAR_G03_TURFFIELD_ROUTE5_WEST_GUARD_FIXTURE_OK badge=true actors=true reciprocal=true native=false"
