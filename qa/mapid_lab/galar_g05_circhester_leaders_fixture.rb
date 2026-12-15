require "json"
require_relative "../../scripts/regions/GalarLateGymStory"
require_relative "../../scripts/regions/GalarCirchesterTrapCourse"
require_relative "../../scripts/regions/GalarCirchesterLeaders"
M=BlueGalarLateGymStory
C=BlueGalarCirchesterLeaders
r=JSON.parse(File.binread(ARGV.fetch(0)))
def ck(v); raise "held Circhester pair proof failed" unless v; end
ck(r.values_at("native","installer","active_transfers","active_battles","trap_paths_unchanged")==[false,false,0,0,true])
ck(r["editions"].keys.sort==["shield","sword"])
Player=Struct.new(:id)
Avatar=Struct.new(:x,:y,:direction)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Map=Struct.new(:map_id,:events)
Temp=Struct.new(:in_battle,:player_transferring)
System=Struct.new(:map_interpreter)
class Interpreter
  def initialize(actor);@actor=actor;@list=actor.list;end
  def get_self;@actor;end
  def running?;true;end
end
C::IDS.each do |ed,id|
  row=r.fetch("editions").fetch(ed.to_s)
  other=ed==:sword ? :shield : :sword
  leader=M::EDITION.fetch(ed)
  ck(row.values_at("event","actor","stand","face","map_id","leader","held_outbreak","outbreak_species")==
    [id,C::AT,C::STAND.first(2),8,nil,M::TRACK.fetch(leader)[1],ed==:sword ? 7692 : 7693,ed==:sword ? "GIGALITH" : "FROSLASS"])
  ck(row["boards"]["course"]==BlueGalarCirchesterTrapCourse::BOARDS.fetch(ed))
  $PokemonGlobal=Object.new
  $player=Player.new(12)
  $game_player=Avatar.new(*C::STAND)
  $game_temp=Temp.new(false,false)
  # Numbers here identify only the synthetic map and the source ledger venue.
  map=7997
  e=Actor.new(id,map,C.event_name(ed),*C::AT,0,[])
  i=Interpreter.new(e)
  $game_system=System.new(i)
  $game_map=Map.new(map,{id=>e})
  proof=Object.new
  story=M.bind(owner:-> {[$PokemonGlobal,$player,12,82]},edition:ed,opal_badge:->(_){true},
    marnie_win:->(_){false},witness:->(_kind,_gym,row,_who){row[:proof].equal?(proof)})
  p={owner:12,starter:82,venue:7008,proof:proof,native_trap_room_variant:ed,real_courses:[1,2,3]}
  entry=p
  calls=0
  wrong=true
  driver=->(la,rules,here) do
    ck(la==leader&&rules==[]&&here.equal?(i))
    calls+=1
    source=wrong ? M::EDITION.fetch(other) : leader
    p.merge(real_battle:true,result:1,trainer:M::TRACK.fetch(source).first(3),roster:M::TEAMS.fetch(source))
  end
  sealed=C.const_get(:Contact).new(ed,map,row.fetch("candidate"),story,->(_){entry},-> {true},
    ->(a,d){a.equal?($game_map)&&d==row["candidate"]},driver)
  ck(!C.offer(ed,i)&&!sealed.offer(i)&&calls==0)
  ck(!story.observe(:mission,:circhester,p.merge(native_trap_room_variant:other)))
  ck(story.observe(:mission,:circhester,p))
  entry=p.merge(native_trap_room_variant:other)
  ck(!sealed.offer(i)&&calls==0)
  entry=p
  ck(!sealed.offer(i)&&calls==1)
  wrong=false
  ck(sealed.offer(i)&&!sealed.offer(i)&&calls==2)
  ck(!story.circhester_done?)
end
puts "MAPID_GALAR_G05_CIRCHESTER_LEADER_WITNESS_SOURCE_OK wrong_course_and_leader_denied=true no_rewards=true native=false"
