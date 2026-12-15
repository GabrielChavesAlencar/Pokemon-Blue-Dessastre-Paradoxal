require "json"
require_relative "../../scripts/regions/GalarPostgameStory"
require_relative "../../scripts/regions/GalarWedgehurstPostgame"
m=BlueGalarPostgameStory
mod=BlueGalarWedgehurstPostgame
r=JSON.parse(File.binread(ARGV.fetch(0)))
def ck(b);raise "G07 Wedgehurst lab-pair proof mismatch" unless b;end
ck(!r["native"]&&!r["installer"]&&r["installed_map_id"].nil?&&r["reserved_map_id"]==m::LAB&&r["new_transfers"]==0&&
   r["events_preserved"]==[7242,7281]&&r.values_at("event","at","stand","face")==
     [mod::ID,mod::AT,mod::STAND.first(2),mod::STAND.last]&&r["event_name"]==mod::NAME)
P=Struct.new(:id)
M=Struct.new(:map_id,:events)
Avatar=Struct.new(:x,:y,:direction)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Temp=Struct.new(:in_battle,:player_transferring)
System=Struct.new(:map_interpreter)
class Scene
  def initialize(actor);@actor=actor;@list=actor.list;end
  def get_self;@actor;end
  def running?;true;end
end

[:sword,:shield].each do |edition|
  $PokemonGlobal=Object.new;$player=P.new(12);$game_player=Avatar.new(*mod::STAND)
  $game_temp=Temp.new(false,false)
  actor=Actor.new(mod::ID,m::LAB,mod::NAME,*mod::AT,0,[])
  interpreter=Scene.new(actor)
  $game_system=System.new(interpreter)
  $game_map=M.new(m::LAB,{mod::ID=>actor})
  owner=-> {[$PokemonGlobal,$player,12,122]}
  token=Object.new; allowed=false
  signed=->(k,r,_,_site){r[:witness].equal?(token)}
  story=m.bind(owner:owner,edition:edition,champion:->(_){allowed},
    summit:{map_id:7090,digest:r["after"],anchor:[22,20]},witness:signed,owns:->(*){false})
  report=->(**x){{owner:12,starter:122,map_id:$game_map.map_id,result:1,witness:token}.merge(x)}
  mode=:wrong_ally
  calls=0
  driver=->(role,i) do
    calls+=1
    ck(role==:wedgehurst_two_brothers&&i.equal?(interpreter))
    report.call(role:(mode==:wrong_role ? :weald_hop : role),native_trainer_battle:true,
      hop_is_native_ally:mode!=:wrong_ally,result:(mode==:loss ? 2 : 1))
  end
  ck(!mod.offer(interpreter)&&!mod.publish!(cohort: :untrusted,digest:r["after"],story:story,
    isolated:-> {true},verify_map:->(*){true},driver:driver))
  bridge=mod.const_get(:Contact).new(r["after"],story,-> {true},->(a,d){d==r["after"]&&a.equal?($game_map)},driver)
  ck(!bridge.offer(interpreter)&&calls==0)
  allowed=true
  $game_map.map_id=m::WEALD
  ck(story.event(:weald_hop,report.call(role: :weald_hop,native_trainer_battle:true)))
  role=edition==:sword ? :sordward_weald : :shielbert_weald
  ck(story.event(:weald_brother,report.call(role:role,native_trainer_battle:true)))
  raid_reports=m::FIRST.map{|gym,species|report.call(stadium:gym,species:species,native_dynamax_outbreak:true)}
  raid_reports[0...-1].each{|t|ck(story.event(:first_stadium,t))}
  $game_map.map_id=m::LAB
  ck(!bridge.offer(interpreter)&&calls==0&&!story.lab_pair_role)
  $game_map.map_id=m::WEALD
  ck(story.event(:first_stadium,raid_reports.last))
  ck(!bridge.offer(interpreter)&&calls==0)
  $game_map.map_id=m::LAB
  $game_player.direction=2;ck(!bridge.offer(interpreter)&&calls==0);$game_player.direction=8
  [:wrong_ally,:wrong_role,:loss].each{|k|mode=k;ck(!bridge.offer(interpreter)&&story.lab_pair_role)}
  mode=:valid;ck(bridge.offer(interpreter)&&!story.lab_pair_role&&!bridge.offer(interpreter)&&calls==4)
end
puts "MAPID_GALAR_G07_WEDGEHURST_LAB_PAIR_WITNESS_SOURCE_OK editions=2 authentic_hop_required=true native=false"
