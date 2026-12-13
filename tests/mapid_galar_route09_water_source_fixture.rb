require_relative "../scripts/regions/GalarRoute9WaterStory"
m=BlueGalarRoute9WaterStory
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(3)
$game_map=Struct.new(:map_id).new(7019)
$game_player=Struct.new(:x,:y).new(10,11)
approved=Object.new
land=false
prior=true
owner=lambda{[$PokemonGlobal,$player,3,7]}
proof=lambda{|**r|{owner:3,starter:7,signed:approved}.merge(r)}
x=m.bind(owner:owner,land_bike:lambda{|_|land},circhester_done:lambda{|_|prior},
         attest:lambda{|_,r,_|r[:signed].equal?(approved)},
         water_cell:lambda{|name,from,to,_|name==:route9_exact_shore&&from==[10,11]&&to==[10,12]})
def ck(x)
  raise "Route 9 source guard failed" unless x
end
yell=proof.call(result:1,trainer:m::YELL,roster:m::YELL_TEAM,native_trainer_battle:true)
marnie=proof.call(result:1,trainer:m::MARNIE,roster:m::MARNIE_TEAM,native_trainer_battle:true)
doc=proof.call(checked_existing_land_bike:true)
ck(!x.action(:yell_win,yell))
land=true
ck(!x.action(:doctor,doc))
ck(!x.shore_step?([10,11],[10,12],proof.call))
ck(!x.action(:yell_win,yell.merge(result:2)))
ck(x.action(:yell_win,yell))
ck(!x.action(:marnie_win,marnie))
ck(x.action(:doctor,doc))
ck(!x.action(:doctor,doc))
ck(x.shore_step?([10,11],[10,12],proof.call))
ck(!x.shore_step?([10,11],[10,13],proof.call))
ck(!x.shore_step?([10,11],[10,10],proof.call))
ck(!x.side_entrance?(proof.call(destination:7009)))
ck(x.action(:marnie_win,marnie))
ck(!x.side_entrance?(proof.call(destination:7010)))
ck(x.side_entrance?(proof.call(destination:7009)))
$game_map.map_id=347
ck(!x.side_entrance?(proof.call(destination:7009)))
ck(!x.shore_step?([10,11],[10,12],proof.call))
puts "MAPID_GALAR_G05_ROUTE9_WATER_MODE_MARNIE_SOURCE_OK native=false installer=false"
