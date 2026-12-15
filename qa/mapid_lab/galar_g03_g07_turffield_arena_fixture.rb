require "json"
require_relative "../../scripts/regions/GalarFirstThreeGyms"
require_relative "../../scripts/regions/GalarTurffieldMilo"
require_relative "../../scripts/regions/GalarFirstStadiumOutbreaks"
r=JSON.parse(File.binread(ARGV.fetch(0)))
m=BlueGalarTurffieldMilo; badges=BlueGalarFirstThreeGyms; w=BlueGalarFirstStadiumOutbreaks
def ck(v);raise "Turffield signed arena source mismatch" unless v;end
ck(r["map_id"].nil?&&!r["native"]&&!r["installer"]&&r["active_transfers"]==0&&r["active_battles"]==0&&
  r["opening_milo_leader_only"]&&r["dry_floor"]==390&&r["steps_milo_stand"]==15&&r["steps_postgame_stand"]==14&&
  r.fetch("milo").values_at("id","name","at","stand","face")==[m::ID,m::NAME,m::AT,m::STAND.first(2),m::STAND.last]&&
  r.fetch("postgame").values_at("id","species","at","stand","face")==[w::IDS[:turffield],"TSAREENA",w::AT,w::STAND.first(2),w::STAND.last])
Player=Struct.new(:id);Map=Struct.new(:map_id,:events);Avatar=Struct.new(:x,:y,:direction)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Temp=Struct.new(:in_battle,:player_transferring);System=Struct.new(:map_interpreter)
class Scene
  def initialize(actor);@actor=actor;@list=actor.list;end
  def get_self;@actor;end
  def running?;true;end
end
# Synthetic fixture id only, not the approved registry or final native map.
fake=7992
$PokemonGlobal=Object.new;$player=Player.new(61);$game_player=Avatar.new(*m::STAND)
$game_temp=Temp.new(false,false)
actor=Actor.new(m::ID,fake,m::NAME,*m::AT,0,[])
i=Scene.new(actor)
$game_system=System.new(i)
$game_map=Map.new(fake,{m::ID=>actor})
signer=Object.new
owner=-> {[$PokemonGlobal,$player,61,873]}
eligible=true
ledger=badges.attach(owner:owner,prereq:->(gym,_){eligible&&gym==:milo},
   witness:->(_,_,p,_){p[:token].equal?(signer)})
team=badges::TEAMS[:milo]
trainer=badges::TRAINERS[:milo]
proof=->(**x){{owner:61,starter:873,token:signer,result:1,native_trainer_battle:true,roster:team,trainer:trainer}.merge(x)}
driver_calls=0
mode=:loss
driver=->(gym,j) do
  ck(gym==:milo&&j.equal?(i))
  driver_calls+=1
  case mode
  when :loss then proof.call(result:2)
  when :wrong_team then proof.call(roster:[[:TSAREENA,20,0]])
  when :fake then proof.call(native_trainer_battle:false)
  when :forged then proof.call(token:Object.new)
  else proof.call
  end
end
verify=->(map,h){map.equal?($game_map)&&h==r["candidate_hash"]}
ck(!m.offer(i)&&!m.publish!(cohort: :nope,digest:r["candidate_hash"],signed_map:fake,badges:ledger,
  isolated:-> {true},verify_map:verify,driver:driver))
bridge=m.const_get(:Contact).new(fake,r["candidate_hash"],ledger,-> {true},verify,driver)
ck(!bridge.offer(i)&&driver_calls==0)
wooloo=(1..20).to_a
ck(ledger.observe(:mission,:milo,proof.call(complete:true,passes:Array.new(4){wooloo.dup})))
$game_player.direction=2;ck(!bridge.offer(i)&&driver_calls==0);$game_player.direction=8
[:loss,:wrong_team,:fake,:forged].each{|k|mode=k;ck(!bridge.offer(i)&&!ledger.won?(:milo))}
mode=:win
ck(bridge.offer(i)&&ledger.won?(:milo)&&!bridge.offer(i)&&driver_calls==5&&
   !ledger.badge?(:milo)&&!ledger.reward?(:milo)&&!w.offer(:turffield,i))
puts "MAPID_GALAR_G03_G07_TURFFIELD_MILO_SEPARATE_POSTGAME_SOURCE_OK mission=true exact_roster=true badge_granted=false native=false"
