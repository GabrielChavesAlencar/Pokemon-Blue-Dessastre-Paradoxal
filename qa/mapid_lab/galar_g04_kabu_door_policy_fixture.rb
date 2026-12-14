require_relative "../../scripts/regions/GalarKabuDoorPolicy"
def ck(x,m);raise m unless x;end
Map=Struct.new(:map_id)
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(5)
$game_map=Map.new(7101)
same=[$PokemonGlobal,$player,5,880].freeze
phase=:ceremony
admission=false;qual=true;value=nil
r=BlueGalarKabuDoorPolicy.bind(mission:7944,owner:->{same},phase:->(_){phase},
 admission:->(_){admission},verify:->(_,_,_){qual},score:->(_, _){value})
ticket=->{ {owner:same,source:$game_map}.freeze }
ck(r.request(:lobby_main,ticket.call)==:legacy_ceremony,"first ceremony changed")
phase=:fire_challenge
ck(!r.request(:lobby_main,ticket.call),"skipped second hotel")
admission=true
ck(r.request(:lobby_main,ticket.call)==:lobby_to_mission,"cannot enter after authentic story")
old=ticket.call
$game_map=Map.new(7944)
ck(!r.request(:mission_retreat,old)&&r.request(:mission_retreat,ticket.call)==:mission_to_lobby,"return trapped or stale ticket")
scored=[[:litwick,:LITWICK,:captured,1],[:vulpix,:VULPIX,:captured,2],[:sizzlipede,:SIZZLIPEDE,:player_ko,3]]
v={map:7944,owner:5,starter:880,complete:true,captures_and_player_knockouts:scored}.freeze
value=v.merge(captures_and_player_knockouts:scored.first(2)).freeze
ck(!r.request(:mission_finish,ticket.call),"four points opened arena")
value=v.merge(captures_and_player_knockouts:scored.map.with_index{|a,i|i==2 ? [:sizzlipede,:SIZZLIPEDE,:competing_ko,3] : a}).freeze
ck(!r.request(:mission_finish,ticket.call),"competitor point credited")
value=v
qual=false
ck(!r.request(:mission_finish,ticket.call),"unsigned finish opened arena")
qual=true
ck(r.request(:mission_finish,ticket.call)==:mission_to_arena,"five authentic points did not unlock arena")
$PokemonGlobal=Object.new
ck(!r.request(:mission_finish,ticket.call),"other save inherited challenge")
puts "MAPID_GALAR_G04_KABU_DOOR_POLICY_FIXTURE_OK ceremony_kept=true five_points=true retreat=true native=false"
