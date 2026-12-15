require "json"
require_relative "../../scripts/regions/GalarLateGymStory"
require_relative "../../scripts/regions/GalarHammerlockeRaihan"
require_relative "../../scripts/regions/GalarSecondStadiumOutbreaks"
p=JSON.parse(File.binread(ARGV.fetch(0)))
m=BlueGalarHammerlockeRaihan
g=BlueGalarLateGymStory
r=BlueGalarSecondStadiumOutbreaks
def ck(x);raise "signed Hammerlocke source proof mismatch" unless x;end
ck(p["map_id"].nil?&&!p["native"]&&!p["installer"]&&!p["legacy_exterior_touched"]&&
  p["opening_vault_rendezvous_reference"]==7540&&p["active_transfers"]==0&&p["active_battles"]==0&&p["dry_cells"]==276&&
  p["steps"]==[11,9]&&p["raihan"].values_at("id","at","stand","face")==[m::ID,m::AT,m::STAND.first(2),8]&&
  p["haxorus"].values_at("id","at","stand","face")==[r::IDS[:hammerlocke],r::AT,r::STAND.first(2),8]&&
  p["haxorus"]["editions"]=={"sword"=>"HAXORUS","shield"=>"HAXORUS"})
Player=Struct.new(:id); Map=Struct.new(:map_id,:events); Avatar=Struct.new(:x,:y,:direction)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Temp=Struct.new(:in_battle,:player_transferring); System=Struct.new(:map_interpreter)
class Scene
  def initialize(actor);@actor=actor;@list=actor.list;end
  def get_self;@actor;end
  def running?;true;end
end
[:sword,:shield].each do |edition|
  # Synthetic actor-owning map, not a registry assignment.
  map=7993
  $PokemonGlobal=Object.new;$player=Player.new(79);$game_player=Avatar.new(*m::STAND)
  $game_temp=Temp.new(false,false)
  actor=Actor.new(m::ID,map,m::NAME,*m::AT,0,[])
  i=Scene.new(actor)
  $game_system=System.new(i)
  $game_map=Map.new(map,{m::ID=>actor})
  signer=Object.new
  story=g.bind(owner:-> {[$PokemonGlobal,$player,79,21]},edition:edition,
    opal_badge:->(_){true},marnie_win:->(_){true},witness:->(_,_,w,who){w[:token].equal?(signer)})
  receipt=->(gym,**x){{owner:79,starter:21,venue:g::VENUE.fetch(gym),token:signer,result:1}.merge(x)}
  apply=->(kind,gym,**x){story.observe(kind,gym,receipt.call(gym,**x))}
  calls=0;mode=:single
  before=->(_){receipt.call(:raihan)}
  verify=->(venue,sha){venue.equal?($game_map)&&sha==p["candidate"]}
  driver=->(gym,rules,j) do
    ck(gym==:raihan&&rules==["2v2"]&&j.equal?(i))
    calls+=1
    receipt.call(gym,real_double:mode!=:single,real_battle:mode!=:fake,
      trainer:g::TRACK.fetch(gym).first(3),roster:(mode==:cup ? [[:TORKOAL,53,0]] : g::TEAMS.fetch(gym)))
  end
  ck(!m.offer(i)&&!m.publish!(cohort: :unknown,digest:p["candidate"],signed_map:map,badge_story:story,
     isolated:-> {true},verify_map:verify,preflight:before,driver:driver))
  bridge=m.const_get(:Contact).new(map,p["candidate"],story,before,-> {true},verify,driver)
  ck(!bridge.offer(i)&&calls==0)
  actor_c=g::EDITION.fetch(edition)
  ck(apply.call(:mission,:circhester,native_trap_room_variant:edition,real_courses:[1,2,3]))
  ck(apply.call(:leader,:circhester,real_battle:true,trainer:g::TRACK.fetch(actor_c).first(3),roster:g::TEAMS.fetch(actor_c)))
  ck(apply.call(:badge,:circhester,awarded:g::TRACK.fetch(actor_c)[3]))
  ck(apply.call(:mission,:piers,native_blockers_cleared:true,side_entrance_witness:true))
  ck(apply.call(:leader,:piers,real_battle:true,no_dynamax_both_sides:true,trainer:g::TRACK.fetch(:piers).first(3),roster:g::TEAMS.fetch(:piers)))
  ck(apply.call(:badge,:piers,awarded:g::TRACK.fetch(:piers)[3]))
  ck(!apply.call(:mission,:raihan,vault_three_real_duos:[:sebastian,:aria,:camilla])&&!bridge.offer(i)&&calls==0)
  ck(apply.call(:mission,:raihan,vault_three_real_duos:[:sebastian,:camilla,:aria]))
  [:single,:fake,:cup].each{|k|mode=k;ck(!bridge.offer(i)&&story.battle_rules(:raihan,before.call(i))==["2v2"])}
  mode=:yes;ck(bridge.offer(i)&&!bridge.offer(i)&&calls==4&&!story.final_route_allowed?&&!r.offer(:hammerlocke,i))
end
puts "MAPID_GALAR_G05_G07_HAMMERLOCKE_RAIHAN_WITNESS_SOURCE_OK official_duos=3 real_double_required=true badge_granted=false native=false"
