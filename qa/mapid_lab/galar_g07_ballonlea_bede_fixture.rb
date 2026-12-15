require "json"
require_relative "../../scripts/regions/GalarPostgameStory"
require_relative "../../scripts/regions/GalarBallonleaPostgame"
m=BlueGalarPostgameStory
mod=BlueGalarBallonleaPostgame
r=JSON.parse(File.binread(ARGV.fetch(0)))
roster=JSON.parse(File.binread(File.join(__dir__,"galar_g07_ballonlea_bede_roster.json")))
def ck(v);raise "Ballonlea held Bede source proof rejected" unless v;end
ck(roster["role"]=="ballonlea_postgame_bede"&&!roster["active"]&&!roster["gigantamax_armed"]&&
   roster["battle"].include?("not Wyndon")&&roster["party"].map{|species,level,form|[species.to_sym,level,form]}==mod::PARTY&&
   roster["moves"].size==4&&roster["moves"].all?{|row|row.size==4&&row.uniq==row}&&roster["held_items"]==[nil]*4)
b=r.fetch("bede")
ck(r["map_id"].nil?&&!r["native"]&&!r["installer"]&&!r["active_scene"]&&r["active_transfers"]==0&&
   r["north_closed"]&&!r["opal_mounted"]&&r["opal_anchor"]==[17,10]&&r["field_dry_cells"]==276&&
   b.values_at("id","name","at","stand","face")==[mod::ID,mod::NAME,mod::AT,mod::STAND.first(2),mod::STAND.last])
P=Struct.new(:id);M=Struct.new(:map_id,:events);Avatar=Struct.new(:x,:y,:direction)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Temp=Struct.new(:in_battle,:player_transferring);System=Struct.new(:map_interpreter)
class Scene
  def initialize(actor);@actor=actor;@list=actor.list;end
  def get_self;@actor;end
  def running?;true;end
end
[:sword,:shield].each do |edition|
  # The numbers below are fake fixtures only, never chosen assembly IDs.
  fake_ballonlea=7991
  $PokemonGlobal=Object.new;$player=P.new(77);$game_player=Avatar.new(*mod::STAND)
  $game_temp=Temp.new(false,false)
  actor=Actor.new(mod::ID,fake_ballonlea,mod::NAME,*mod::AT,0,[])
  interpreter=Scene.new(actor)
  $game_system=System.new(interpreter)
  $game_map=M.new(m::WEALD,{mod::ID=>actor})
  token=Object.new
  champ=false
  owner=-> {[$PokemonGlobal,$player,77,33]}
  story=m.bind(owner:owner,edition:edition,champion:->(_){champ},summit:{map_id:7992,digest:r["after"],anchor:[22,20]},
    witness:->(_,proof,_,_){proof[:witness].equal?(token)},owns:->(*){false})
  proof=->(**x){{owner:77,starter:33,map_id:$game_map.map_id,witness:token,result:1}.merge(x)}
  calls=0;mode=:loss;expected_digest=r["after"]
  driver=->(role,i) do
    ck(role==:ballonlea_postgame_bede&&i.equal?(interpreter))
    calls+=1
    team=mode==:wyndon ? mod::PARTY.map{|sp,lv,form|[sp,lv-10,form]} : mod::PARTY
    proof.call(native_trainer_battle:true,role:(mode==:opal ? :opal_gym : role),result:(mode==:loss ? 2 : 1),native_opponent_party:team)
  end
  verified=->(map,digest){map.equal?($game_map)&&digest==expected_digest}
  ck(!mod.offer(interpreter)&&!mod.publish!(cohort: :unknown,signed_map:fake_ballonlea,digest:r["after"],
     story:story,isolated:-> {true},verify_map:verified,driver:driver))
  contact=mod.const_get(:Contact).new(fake_ballonlea,r["after"],story,-> {true},verified,driver)
  ck(!contact.offer(interpreter)&&calls==0)
  champ=true
  ck(story.event(:weald_hop,proof.call(native_trainer_battle:true,role: :weald_hop)))
  brother=edition==:sword ? :sordward_weald : :shielbert_weald
  ck(story.event(:weald_brother,proof.call(native_trainer_battle:true,role:brother)))
  m::FIRST.each{|gym,sp|ck(story.event(:first_stadium,proof.call(stadium:gym,species:sp,native_dynamax_outbreak:true)))}
  $game_map.map_id=fake_ballonlea
  ck(!contact.offer(interpreter)&&calls==0&&!story.ballonlea_bede_role)
  $game_map.map_id=m::LAB
  ck(story.event(:lab_pair,proof.call(native_trainer_battle:true,role: :wedgehurst_two_brothers,hop_is_native_ally:true)))
  ck(!contact.offer(interpreter)&&calls==0)
  $game_map.map_id=fake_ballonlea
  expected_digest="0"*64
  ck(!contact.offer(interpreter)&&calls==0)
  expected_digest=r["after"]
  $game_player.x+=1;ck(!contact.offer(interpreter)&&calls==0);$game_player.x-=1
  [:loss,:opal,:wyndon].each{|failure|mode=failure;ck(!contact.offer(interpreter)&&story.ballonlea_bede_role)}
  mode=:win;ck(contact.offer(interpreter)&&!story.ballonlea_bede_role&&!contact.offer(interpreter)&&calls==4)
end
puts "MAPID_GALAR_G07_BALLONLEA_BEDE_SCENE_SOURCE_OK editions=2 preserves_opal=true exact_postgame_party=true native=false"
