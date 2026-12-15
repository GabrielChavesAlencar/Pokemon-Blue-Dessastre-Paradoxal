require "json"
require_relative "../../scripts/regions/GalarPostgameStory"
require_relative "../../scripts/regions/GalarWealdPostgame"
r=JSON.parse(File.binread(ARGV.fetch(0)))
m=BlueGalarPostgameStory;c=BlueGalarWealdPostgame
def ck(v);raise "Weald late shrine source proof mismatch" unless v;end
ck(r["existing_reserved_map_id"]==m::WEALD&&!r["native"]&&!r["installer"]&&!r["late_active"]&&
  r["new_ids"]==0&&r["active_transfers"]==0&&r["dry_before"]==374&&r["dry_late"]>404&&
  r["preserved_event_ids"]==[7022,7201,7202,7203,7204,7205,7206,7207,7211,7212]&&
  r.fetch("shared_altar").values_at("id","at","stand","face")==[c::ID,c::AT,c::STAND.first(2),c::STAND.last])
P=Struct.new(:id);M=Struct.new(:map_id,:events);Avatar=Struct.new(:x,:y,:direction)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Temp=Struct.new(:in_battle,:player_transferring);System=Struct.new(:map_interpreter)
class Scene
  def initialize(actor);@actor=actor;@list=actor.list;end
  def get_self;@actor;end
  def running?;true;end
end
[:sword,:shield].each do |edition|
  $PokemonGlobal=Object.new;$player=P.new(77);$game_player=Avatar.new(*c::STAND)
  $game_temp=Temp.new(false,false)
  actor=Actor.new(c::ID,m::WEALD,c::NAME,*c::AT,0,[])
  i=Scene.new(actor)
  $game_system=System.new(i)
  $game_map=M.new(m::WEALD,{c::ID=>actor})
  token=Object.new; champ=false
  owner=-> {[$PokemonGlobal,$player,77,33]}
  summit={map_id:7992,digest:r["late_candidate"],anchor:[22,20]}
  story=m.bind(owner:owner,edition:edition,champion:->(_){champ},summit:summit,
    witness:->(_,proof,_,_){proof[:witness].equal?(token)},owns:->(_,species,id){species==m::TITLE[edition]&&id==66})
  proof=->(**x){{owner:77,starter:33,map_id:$game_map.map_id,witness:token,result:1}.merge(x)}
  mode=:wrong
  cb=->(tag,role,_) {proof.call(native_trainer_battle:true,role:(mode==:wrong ? :unrelated : role))}
  expected=r["opening_unchanged"]
  verified=->(map,digest){map.equal?($game_map)&&digest==expected}
  ck(!c.offer(i)&&!c.publish!(cohort: :unknown,signed_map:m::WEALD,digest:r["late_candidate"],story:story,
       isolated:-> {true},verify_map:verified,driver:cb))
  bridge=c.const_get(:Contact).new(m::WEALD,r["late_candidate"],story,-> {true},verified,cb)
  ck(!bridge.offer(i)&&!story.weald_postgame_contact)
  champ=true
  ck(!bridge.offer(i)) # right actor, but opening digest must never trigger the postgame scene
  expected=r["late_candidate"]
  ck(!bridge.offer(i)&&story.weald_postgame_contact==[:weald_hop,:weald_hop])
  mode=:correct;ck(bridge.offer(i))
  twin=edition==:sword ? :sordward_weald : :shielbert_weald
  ck(story.weald_postgame_contact==[:weald_brother,twin]&&bridge.offer(i)&&!bridge.offer(i))
  m::FIRST.each{|gym,sp|ck(story.event(:first_stadium,proof.call(stadium:gym,species:sp,native_dynamax_outbreak:true)))}
  $game_map.map_id=m::LAB
  ck(story.event(:lab_pair,proof.call(native_trainer_battle:true,role: :wedgehurst_two_brothers,hop_is_native_ally:true)))
  m::SECOND_SHARED.merge(m::SECOND_VARIANT[edition]).each do |gym,sp|
    ck(story.event(:second_stadium,proof.call(stadium:gym,species:sp,native_dynamax_outbreak:true)))
  end
  ck(story.event(:ballonlea_bede,proof.call(native_trainer_battle:true,role: :ballonlea_postgame_bede)))
  $game_map.map_id=m::PLANT
  ck(story.event(:plant_brother,proof.call(native_trainer_battle:true,
    role:(edition==:sword ? :shielbert_plant : :sordward_plant))))
  $game_map.map_id=summit[:map_id]
  loc={anchor:summit[:anchor],site_digest:summit[:digest]}
  ck(story.event(:calm_opposite,proof.call(**loc,species:m::OPPOSITE[m::TITLE[edition]],native_wild_win:true,stock_capture:false)))
  ck(story.event(:primary_catch,proof.call(**loc,species:m::TITLE[edition],personal_id:66,
     stock_capture:true,caught_here_after_normal_battle:true)))
  $game_map.map_id=m::WEALD
  ck(story.weald_postgame_contact==[:weald_hop_final,:weald_hop_final]&&bridge.offer(i)&&!bridge.offer(i))
end
puts "MAPID_GALAR_G07_WEALD_ALTAR_THREE_STORY_BEATS_SOURCE_OK editions=2 existing_site=1 native=false"
