require "json"
require_relative "../../scripts/regions/GalarPostgameStory"
require_relative "../../scripts/regions/GalarSecondStadiumOutbreaks"
m=BlueGalarPostgameStory
c=BlueGalarSecondStadiumOutbreaks
rec=JSON.parse(File.binread(ARGV.fetch(0)))
def ck(v);raise "exact second-wave source proof mismatch" unless v;end
a=rec.fetch("second_wave")
ck(rec["source_rooms"]==3&&rec["signed_visual_sites"]==4&&rec["stow_single_shared_arena"]&&
  rec["original_stow_cast_preserved"]==7558&&rec["active_transfers"]==0&&rec["live_actors"]==0&&
  !rec["native"]&&!rec["installer"]&&a["stow"]["hero_or_gym_preserved"]==[7558]&&
  a["hammerlocke"]["held_room_candidate"].nil?&&a["hammerlocke"].key?("not_materialized_reason"))
ck(a.all?{|k,r|r["event"]==c::IDS[k.to_sym]&&r["installed_map_id"].nil?&&r["actor"]==c::AT&&
   r["stand"]==c::STAND.first(2)&&r["face"]==c::STAND.last&&
   r["species_by_edition"].to_h{|e,sp|[e.to_sym,sp.to_sym]}==c::SPECIES.fetch(k.to_sym)})
P=Struct.new(:id);M=Struct.new(:map_id,:events);Avatar=Struct.new(:x,:y,:direction)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Temp=Struct.new(:in_battle,:player_transferring);System=Struct.new(:map_interpreter)
class Scene
  def initialize(actor);@actor=actor;@list=actor.list;end
  def get_self;@actor;end
  def running?;true;end
end
[:sword,:shield].each do |edition|
  $PokemonGlobal=Object.new;$player=P.new(78);$game_player=Avatar.new(*c::STAND)
  $game_temp=Temp.new(false,false);$game_map=M.new(m::WEALD,{})
  genuine=Object.new
  who=-> {[$PokemonGlobal,$player,78,31]}
  story=m.bind(owner:who,edition:edition,champion:->(_){true},
      summit:{map_id:7998,anchor:[22,20],digest:"a"*64},
      owns:->(*){false},witness:->(_,proof,_,_){proof[:token].equal?(genuine)})
  p=->(**x){{owner:78,starter:31,map_id:$game_map.map_id,result:1,token:genuine}.merge(x)}
  ck(story.event(:weald_hop,p.call(role: :weald_hop,native_trainer_battle:true)))
  sibling=edition==:sword ? :sordward_weald : :shielbert_weald
  ck(story.event(:weald_brother,p.call(role:sibling,native_trainer_battle:true)))
  m::FIRST.each{|gym,sp|ck(story.event(:first_stadium,p.call(stadium:gym,species:sp,native_dynamax_outbreak:true)))}
  ck(!story.second_stadium_outbreak(:stow))
  $game_map.map_id=m::LAB
  ck(!story.event(:lab_pair,p.call(role: :wedgehurst_two_brothers,native_trainer_battle:true,hop_is_native_ally:false)))
  ck(story.event(:lab_pair,p.call(role: :wedgehurst_two_brothers,native_trainer_battle:true,hop_is_native_ally:true)))
  worlds=c::SPECIES.keys
  worlds.each_with_index do |role,i|
    # Fixture numbers only; the receipt verifies no live MapIDs.
    map=7990+i
    site=c::SITES.fetch(role)
    elm=c::IDS.fetch(role)
    name="GALAR_G07_SECOND_OUTBREAK_#{role.to_s.upcase}"
    actor=Actor.new(elm,map,name,*c::AT,0,[])
    j=Scene.new(actor);$game_map=M.new(map,{elm=>actor});$game_system=System.new(j)
    expected=a[role.to_s]["art"].ljust(64,"0")
    fc=->(live,digest){live.equal?($game_map)&&digest==expected}
    mode=:wrong
    call_count=0
    d=->(gym,sp,w) do
      ck(gym==site&&w.equal?(j))
      call_count+=1
      p.call(stadium:gym,species:(mode==:wrong ? :PIKACHU : sp),native_dynamax_outbreak:mode!=:fake)
    end
    bridge=c.const_get(:Contact).new(role,map,expected,story,-> {true},fc,d)
    ck(!c.offer(role,j))
    if !c::SPECIES.fetch(role).key?(edition)
      # Reject the other edition's physical arena even with a matching
      # interpreter, actor, fake source host and player stance.
      ck(!bridge.offer(j)&&call_count==0)
      next
    end
    ck(!bridge.offer(j)&&call_count==1)
    mode=:fake;ck(!bridge.offer(j)&&call_count==2)
    mode=:yes;ck(bridge.offer(j)&&!bridge.offer(j)&&call_count==3&&!story.second_stadium_outbreak(site))
  end
end
puts "MAPID_GALAR_G07_SECOND_OUTBREAK_WITNESSES_SOURCE_OK editions=2 wrong_arena_variant_rejected=true native=false"
