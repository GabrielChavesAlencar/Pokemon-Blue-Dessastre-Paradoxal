require_relative "../scripts/regions/GalarNativeActionTransit"
require_relative "../scripts/regions/GalarHulburyArrival"
module EventHandlers
 @listeners={}
 def self.add(a,b,p);@listeners[[a,b]]=p;end
 def self.notify(mid,map);@listeners.fetch([:on_leave_map,:blue_galar_signed_action_transit]).call(mid,map);end
end
module BlueRegions
 def self.snapshot;{"current"=>"GALAR"};end
end
P=Struct.new(:id)
W=Struct.new(:map_id,:tag)
Avatar=Struct.new(:x,:y,:direction)
Temp=Struct.new(:player_transferring,:in_battle,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction)
SystemState=Struct.new(:map_interpreter)
class Interp
 def running?;true;end
end
class Scene_Map
 def transfer_player
   t=$game_temp
   map=W.new(0,:rail_verified)
   EventHandlers.notify(t.player_new_map_id,map)
   map.map_id=t.player_new_map_id
   $game_map=map
   $game_player.x,$game_player.y,$game_player.direction=[t.player_new_x,t.player_new_y,t.player_new_direction]
   t.player_transferring=false
   :stock_return
 end
end
$scene=Scene_Map.new
$map_factory=Object.new
$game_temp=Temp.new(false,false,7004,1,31,6)
$game_system=SystemState.new(Interp.new)
$PokemonGlobal=Object.new
$player=P.new(11)
$game_player=Avatar.new(82,14,6)
$game_map=W.new(7015,:rail_verified)
pin="e"*64
outer=true
done=false
allowed_action=true
starter=21
owner=-> {[$PokemonGlobal,$player,$player.id,starter]}
i=$game_system.map_interpreter
def ck(v);raise "Hulbury arrival proof overaccepted" unless v;end
b=BlueGalarHulburyArrival.prepare(cohort:pin,owner:owner,
  verify_role:->(m,r,h){h==pin&&m.tag==:rail_verified&&m.map_id=={route5:7015,hulbury:7004}[r]},
  action:->(candidate,m,o){allowed_action&&candidate.equal?(i)&&m.map_id==7015&&o[3]==starter},
  route_leave:->(to,proof){done&&to==7004&&proof.values_at(:map,:to,:owner,:starter,:kind)==[7015,7004,11,21,:physical_door]},
  outer_ready:->{outer},return_action:->(a,m,_){a.equal?(i)&&m.map_id==7004})
ck(!BlueGalarHulburyArrival.authorize!(i)&&!BlueGalarHulburyArrival.publish!(b))
ck(b&&b.bind!&&BlueGalarNativeActionTransit.install!)
ck(BlueGalarHulburyArrival.publish!(b)&&!BlueGalarHulburyArrival.publish!(b))
ck(!b.authorize!(i))
done=true
ck(!b.authorize!(Interp.new))
allowed_action=false
ck(!b.authorize!(i))
allowed_action=true
ck(BlueGalarHulburyArrival.authorize!(i))
$game_temp.player_transferring=true
$game_temp.player_new_x=2
ck($scene.transfer_player==:stock_return&&!b.arrived?(owner.call))
$game_map=W.new(7015,:rail_verified)
$game_player.x,$game_player.y,$game_player.direction=[82,14,6]
$game_temp.player_new_x=1
ck(BlueGalarHulburyArrival.authorize!(i))
$game_temp.player_transferring=true
ck($scene.transfer_player==:stock_return&&b.arrived?(owner.call))
preserved=$PokemonGlobal
$PokemonGlobal=Marshal.load(Marshal.dump(preserved))
ck(b.arrived?(owner.call))
$player=P.new(12)
ck(!b.arrived?(owner.call))
$player=P.new(11)
starter=22
ck(!b.arrived?(owner.call))
starter=21
$game_map.tag=:wrong
ck(!b.arrived?(owner.call))
$game_map.tag=:rail_verified
$game_player.x,$game_player.y,$game_player.direction=[1,31,4]
$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=[7015,82,14,4]
previous=Marshal.dump($PokemonGlobal)
ck(BlueGalarHulburyArrival.return_west!(i))
$game_temp.player_transferring=true
ck($scene.transfer_player==:stock_return&&$game_map.map_id==7015&&!b.arrived?(owner.call))
ck(Marshal.dump($PokemonGlobal)==previous)
puts "MAPID_GALAR_G03_HULBURY_WEST_RETURN_SOURCE_OK same_owner=true writes=0 native=false"
puts "MAPID_GALAR_G03_HULBURY_ARRIVAL_LEDGER_SOURCE_OK stock_transfer_fixture=true same_owner=true native=false"
