require "json"
require_relative "../../scripts/regions/GalarRegionalAccess"
m=BlueGalarRegionalAccess
r=JSON.parse(File.binread(ARGV.fetch(0)))
p=r.fetch("port");h=r.fetch("home")
def ck(v);raise "G08 physical agent held access source proof mismatch" unless v;end
ck(!r["native"]&&!r["enabled"]&&!r["installer"]&&!r["shared_save_changed"]&&r["active_transfers"]==0&&r["new_ids"]==0&&
   p.values_at("reserved_map_id","event","actor","arrival")==[m::TOWN,m::ID,m::AT,m::STAND]&&
   p["prior_events"]==[1,2,3,7022,7210]&&[h["reserved_map_id"],*h["tile"]]==m::HOME)
proof={base:"a"*64,catalog:"b"*64,cohort:"c"*64,home:h["body"],port:p["candidate"]}
Avatar=Struct.new(:x,:y,:direction);M=Struct.new(:map_id,:events)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list);Temp=Struct.new(:in_battle,:player_transferring);System=Struct.new(:map_interpreter)
class Scene
  def initialize(actor);@self_actor=actor;@list=actor.list;end
  def get_self;@self_actor;end
  def running?;true;end
end
a=Actor.new(m::ID,m::TOWN,m::NAME,*m::AT,0,[])
i=Scene.new(a)
$game_map=M.new(m::TOWN,{m::ID=>a});$game_player=Avatar.new(*m::STAND)
$game_temp=Temp.new(false,false);$game_system=System.new(i)
badge_ignored=0; owner=Object.new; $PokemonGlobal=owner; sentinel=Object.new
expected_port=p["candidate"]
check=->(role,id,point,digest) do
  case role
  when :galar_port then id==m::TOWN&&point==m::STAND&&digest==expected_port
  when :galar_home then id==m::HOME.first&&point==m::HOME[1,3]&&digest==h["body"]
  else false
  end
end
auth=->(action,obj,_) do
  case action
  when :physical_reciprocal_agent then obj[:receipt].equal?(sentinel)&&obj[:region]==:known
  when :native_title then obj==:galar
  when :physical_postwick_agent then obj.equal?(i)
  when :other_installed_physical_agent then obj.first==:known
  else false
  end
end
lookup=->(_) {{known:{arrival:[77,19,24,2],proof:"d"*64},unknown:{arrival:[456,0,0,2],proof:"e"*64},
               bedroom:{arrival:m::HOME,proof:"d"*64}}}
ck(m.valid_proof?(proof)&&!m.publish!(cohort: :preview,proof:proof,isolated:-> {true},inspect_role:check,
      authorize_origin:auth,destinations:lookup)&&!m.offer(i)&&!m.new_game(:fresh_native_title))
port=m.const_get(:Access).new(proof,-> {true},check,auth,lookup)
ck(port.arrival(region: :known,receipt:sentinel)==[m::TOWN,*m::STAND]&&!port.arrival(region: :unknown,receipt:sentinel))
ck(!port.new_game(:continue)&&!port.new_game(:visit)&&port.new_game(:fresh_native_title)==m::HOME&&
   !port.offer(Scene.new(a))&&port.offer(i)=={routes:{known:[77,19,24,2]},engine_transfer_performed:false,
     requires_player_destination_confirmation:true})
$game_temp.player_transferring=true;ck(!port.offer(i));$game_temp.player_transferring=false
expected_port=p["before"]
ck(!port.offer(i)&&!port.arrival(region: :known,receipt:sentinel))
ck($PokemonGlobal.equal?(owner)&&$game_map.map_id==m::TOWN&&[$game_player.x,$game_player.y,$game_player.direction]==m::STAND)
puts "MAPID_GALAR_G08_POSTWICK_SHARED_ACCESS_SOURCE_OK modes=3 same_save_untouched=true real_host_required=true native=false"
