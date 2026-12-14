require "json"
require "digest"
require_relative "../../scripts/regions/GalarNativeActionTransit"
require_relative "../../scripts/regions/GalarKabuDoorPolicy"
module BlueGalarRailEngineEnvelope
  def self.sha256(x);Digest::SHA256.hexdigest(x);end
end
module EventHandlers
  @h={}
  def self.add(k,id,fn);@h[[k,id]]=fn;end
  def self.fire(k,*a);@h.each{|(s,_),f|f.call(*a) if s==k};end
end
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:id,:map_id,:x,:y,:trigger,:name,:list)
Interpreter=Struct.new(:e) do
  def get_self;e;end
  def running?;true;end
end
class Scene_Map
  def transfer_player
    temp=$game_temp
    hit=Map.new(0,{})
    EventHandlers.fire(:on_leave_map,temp.player_new_map_id,hit)
    hit.map_id=temp.player_new_map_id
    $game_map=hit
    $game_player.x,$game_player.y,$game_player.direction=temp.player_new_x,temp.player_new_y,temp.player_new_direction
    temp.player_transferring=false
  end
end
def ck(v,s);raise s unless v;end
dir=ARGV.fetch(0);rec=JSON.parse(File.binread(File.join(dir,"receipt.json")))
src=File.binread(File.join(dir,"GalarKabuDoorTransit.rb"))
ck(Digest::SHA256.hexdigest(src)==rec["script"]&&!rec["armed"]&&!rec["native"],"wrong source packet")
eval(src,TOPLEVEL_BINDING,"GalarKabuDoorTransit.rb",1)
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(88)
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new
$game_temp=Struct.new(:in_battle,:player_transferring,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction).new(false,false)
$scene=Scene_Map.new
$map_factory=Object.new
who=[$PokemonGlobal,$player,88,456].freeze
pins=rec["map_pins"].transform_keys(&:to_i);mid=(pins.keys-[7101,7103]).fetch(0)
stage=:ceremony;allowed=false;entry=:start;score=nil
sink=[]
phase=->(_){stage};owner=->{who}
p=BlueGalarKabuDoorPolicy.bind(mission:mid,owner:owner,phase:phase,admission:->(_){allowed},
  verify:->(k,t,_){ k==:score ? t.equal?(score) : t[:source].equal?($game_map) },score:->(*_){score})
g=BlueGalarKabuDoorTransit
gate=g.prepare(cohort:rec["cohort"],mission:mid,map_pins:pins,policy:p,owner:owner,phase:phase,
  verify:->(_,m,id,pin,*_){m.equal?($game_map)&&pins[id]==pin},on_arrival:->(k,c,o){sink<<[k,c[:at],o[2]];true},
  entry_action:->(*_){entry})
ck(gate&&g.publish!(gate)&&BlueGalarNativeActionTransit.install!,"could not bind signed staged doors")
at=->(route){
  row=g::POSES.fetch(route);map,eid,cap,pose,name=row;map||=mid
  e=Actor.new(eid,map,*cap,0,name,[])
  $game_map=Map.new(map,{eid=>e})
  $game_player.x,$game_player.y,$game_player.direction=pose
  i=Interpreter.new(e);i.instance_variable_set(:@list,e.list)
  $game_system.map_interpreter=i
}
warp=->(tag,route,wrong=false){
  i=at.call(route)
  ck(g.authorize!(tag,i)&&!g.authorize!(tag,i),"signed stock ticket was not exclusive")
  t=rec["routes"][route.to_s][1,4].dup;t[1]+=1 if wrong
  $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=t
  $game_temp.player_transferring=true
  before=sink.size;$scene.transfer_player
  ck(sink.size==before+(wrong ? 0 : 1),"incorrect landing witness")
}
i=at.call(:lobby_to_mission)
ck(!g.handles?(:lobby_main)&&!g.authorize!(:lobby_main,i),"opening ceremony no longer falls back")
stage=:fire_challenge
ck(g.handles?(:lobby_main)&&!g.authorize!(:lobby_main,i),"ceremony bypassed challenge gate")
allowed=true
warp.call(:lobby_main,:lobby_to_mission,true)
warp.call(:lobby_main,:lobby_to_mission)
ck(!g.authorize!(:mission_retreat,at.call(:mission_to_lobby)),"beginning mission also transferred out")
entry=:retreat
warp.call(:mission_retreat,:mission_to_lobby)
ck(!g.authorize!(:mission_finish,at.call(:mission_to_arena)),"skipped five points")
score={map:mid,owner:88,starter:456,complete:true,captures_and_player_knockouts:
  [[:litwick,:LITWICK,:captured,1],[:vulpix,:VULPIX,:captured,2],[:sizzlipede,:SIZZLIPEDE,:player_ko,3]]}.freeze
warp.call(:mission_finish,:mission_to_arena)
ck(sink.map(&:first)==[:lobby_to_mission,:mission_to_lobby,:mission_to_arena],"wrong route list")
puts "MAPID_GALAR_G04_KABU_DOOR_TRANSIT_FIXTURE_OK routes=3 ceremony_fallback=true native=false"
