require_relative "../scripts/regions/GalarFourthBadgeMural"
require_relative "../scripts/regions/GalarStowArenaCast"
P=Struct.new(:id)
Map=Struct.new(:map_id,:events)
Avatar=Struct.new(:x,:y,:direction)
Temp=Struct.new(:in_battle,:player_transferring)
Sys=Struct.new(:map_interpreter)
Actor=Struct.new(:name,:map_id,:x,:y,:trigger,:list)
class I
 def initialize(e);@e=e;@list=e.list;end
 def get_self;@e;end
 def running?;true;end
end
def ck(v);raise "Stow arena sequence could be skipped or wrong edition accepted" unless v;end
m=BlueGalarStowArenaCast
[:sword,:shield].each do |edition|
  $PokemonGlobal=Object.new;$player=P.new(9)
  $game_player=Avatar.new(17,11,8)
  $game_temp=Temp.new(false,false)
  actor=Actor.new("GALAR_STOW_EDITION_LEADER",7006,17,10,0,[0])
  $game_map=Map.new(7006,{7558=>actor})
  i=I.new(actor)
  $game_system=Sys.new(i)
  story=BlueGalarFourthBadgeMural.build(meta:$PokemonGlobal,player:$player,owner:9,starter:22,edition:edition,
    verify:->(_action,_p,_o){true})
  results=[]
  award=false
  wins=false
  g=m.prepare(story:story,edition:edition,owner:-> {[$PokemonGlobal,$player,9,22]},
    attest:->(map,e){map.equal?($game_map)&&e.equal?(actor)},armed:->{true},
    battle:->(lead,rows,ace,_){results<<[lead,rows,ace];wins&&:native},
    battle_result:->(res,leader,team,ace,_o){res==:native&&team.last.first==ace},
    award:->(badge,reward,_){award&&{badge:badge,reward:reward,complete:true}.freeze})
  ck(g.interact!(i)==:blocked&&results.empty?)
  ck(story.contact(:begin_mission,{}))
  (1..3).each do |n|
    ck(story.contact(:course_trainer_victory,{result:1}))
    ck(story.contact(:course_exit,{course:n}))
  end
  ck(g.interact!(i)==:retry)
  wins=true
  ck(g.interact!(i)==:reward_pending)
  ck(results.size==2&&results.last[0]==(edition==:sword ? :BEA : :ALLISTER))
  award=true
  ck(g.interact!(i)==:complete&&results.size==2&&g.interact!(i)==:blocked)
end
puts "MAPID_GALAR_G04_STOW_ARENA_ACTION_SOURCE_OK editions=2 reward_retry=true native=false"
