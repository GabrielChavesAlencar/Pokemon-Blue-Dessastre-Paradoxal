require "json"
require_relative "../../scripts/regions/GalarPostgameStory"
require_relative "../../scripts/regions/GalarFirstStadiumOutbreaks"
m=BlueGalarPostgameStory
c=BlueGalarFirstStadiumOutbreaks
receipt=JSON.parse(File.binread(ARGV.fetch(0)))
def ck(value);raise "signed first-outbreak arena source mismatch" unless value;end
sites=receipt.fetch("first_wave")
ck(!receipt["native"]&&!receipt["installer"]&&receipt["active_transfers"]==0&&receipt["live_actors"]==0&&
  receipt["signed_visual_seats"]==3&&receipt["native_format_candidates"]==1&&
  sites.fetch("hulbury")["preserved_native_events"]==[1])
ck(sites.to_h{|name,v|[name.to_sym,v["species"].to_sym]}==m::FIRST&&m::FIRST==c::SPECIES)
ck(sites.all?{|name,v| v["bound_map_id"].nil?&&v["id"]==c::IDS[name.to_sym]&&v["actor"]==c::AT&&
  v["stand"]==c::STAND.first(2)&&v["face"]==c::STAND.last&& (!!v["candidate"]==(name=="hulbury"))})
P=Struct.new(:id);M=Struct.new(:map_id,:events);Avatar=Struct.new(:x,:y,:direction)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Temp=Struct.new(:in_battle,:player_transferring);System=Struct.new(:map_interpreter)
class Scene
  def initialize(actor);@actor=actor;@list=actor.list;end
  def get_self;@actor;end
  def running?;true;end
end
[:sword,:shield].each do |edition|
  $PokemonGlobal=Object.new;$player=P.new(4);$game_player=Avatar.new(*c::STAND)
  $game_temp=Temp.new(false,false)
  $game_map=M.new(m::WEALD,{})
  genuine=Object.new
  owner=-> {[$PokemonGlobal,$player,4,55]}
  story=m.bind(owner:owner,edition:edition,champion:->(_){true},
     summit:{map_id:7996,anchor:[22,20],digest:"9"*64},
     witness:->(_,w,_,_){w[:token].equal?(genuine)},owns:->(*){false})
  report=->(**x){{owner:4,starter:55,map_id:$game_map.map_id,token:genuine,result:1}.merge(x)}
  ck(m::FIRST.keys.none?{|s|story.first_stadium_species(s)})
  ck(story.event(:weald_hop,report.call(role: :weald_hop,native_trainer_battle:true)))
  twin=edition==:sword ? :sordward_weald : :shielbert_weald
  ck(story.event(:weald_brother,report.call(role:twin,native_trainer_battle:true)))
  ck(!story.lab_pair_role)
  m::FIRST.each_with_index do |(site,species),i|
    # Synthetic map certificates exercise the relay without allocating game MapIDs.
    id=7990+i; hash=sites[site.to_s]["board"].ljust(64,"0"); mode=:wrong
    name="GALAR_G07_FIRST_OUTBREAK_#{site.to_s.upcase}"
    actor=Actor.new(c::IDS[site],id,name,*c::AT,0,[])
    j=Scene.new(actor)
    $game_map=M.new(id,{c::IDS[site]=>actor});$game_system=System.new(j)
    verify=->(map,claimed){map.equal?($game_map)&&claimed==hash}
    cb=->(role,s,i2) do
      ck(role==site&&s==species&&i2.equal?(j))
      report.call(stadium:role,species:(mode==:wrong ? :PIKACHU : s),native_dynamax_outbreak:mode!=:fake)
    end
    ck(!c.offer(site,j)&&!c.publish!(cohort: :unknown,site:site,digest:hash,signed_map:id,story:story,
         isolated:-> {true},verify_map:verify,driver:cb))
    t=c.const_get(:Contact).new(site,id,hash,story,-> {true},verify,cb)
    ck(!t.offer(j)&&story.first_stadium_species(site)==species)
    mode=:fake;ck(!t.offer(j)&&story.first_stadium_species(site)==species)
    mode=:yes;$game_map.map_id=id+10;ck(!t.offer(j));$game_map.map_id=id
    ck(t.offer(j)&&!story.first_stadium_species(site)&&!t.offer(j))
  end
  ck(story.lab_pair_role==:wedgehurst_two_brothers)
end
puts "MAPID_GALAR_G07_FIRST_OUTBREAK_WITNESSES_SOURCE_OK editions=2 stadiums=3 exact_species=true native=false"
