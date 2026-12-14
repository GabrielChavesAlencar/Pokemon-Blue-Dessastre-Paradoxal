require_relative "../scripts/regions/GalarNativeActionTransit"

module EventHandlers
  @listeners={}
  def self.add(trigger,key,p)
    @listeners[[trigger,key]]=p
  end
  def self.turn(mid,map)
    @listeners.fetch([:on_leave_map,:blue_galar_signed_action_transit]).call(mid,map)
  end
end
Room=Struct.new(:map_id)
Hero=Struct.new(:x,:y,:direction)
Temp=Struct.new(:player_transferring,:in_battle,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction)
Interp=Struct.new(:running?)
Sys=Struct.new(:map_interpreter)
class Scene_Map
  def transfer_player
    g=$game_temp
    incoming=Room.new(0)
    EventHandlers.turn(g.player_new_map_id,incoming)
    incoming.map_id=g.player_new_map_id
    $game_map=incoming
    $game_player.x=g.player_new_x
    $game_player.y=g.player_new_y
    $game_player.direction=g.player_new_direction
    g.player_transferring=false
    :native_game_fixture_return
  end
end
def c(ok)
  raise "Signed Galar transfer source fixture failed" unless ok
end
transit=BlueGalarNativeActionTransit
$game_map=Room.new(7101)
$game_player=Hero.new(12,3,8)
$game_temp=Temp.new(false,false,7103,19,27,8)
$game_system=Sys.new(Interp.new(true))
$scene=Scene_Map.new
$map_factory=Object.new
record=[]
verified=[]
owner=Object.new
ok=lambda{|step,tx,o|verified<<step; o.equal?(owner)&&tx[:signed]==true}
receiver=lambda{|r|record<<r; true}
c(transit.configure!(scope: :ceremony,cohort:"a"*64,verify:ok,accepted:receiver))
hulbury_gate=false
c(transit.configure!(scope: :hulbury_approach,cohort:"b"*64,
  verify:->(step,t,o){hulbury_gate && o.equal?(owner) && t[:signed]==true},
  accepted:receiver))
tx=lambda{|key,id|{key:key,source:$game_map,target:[id,19,27,8].freeze,
                   identity:owner,interpreter:$game_system.map_interpreter,signed:true}.freeze}
c(!transit.arm(:ceremony,tx.call(:lobby_arena,7103)))
c(transit.install!)
c(!transit.arm(:ceremony,tx.call(:lobby_arena,7102)))
c(transit.arm(:ceremony,tx.call(:lobby_arena,7103)))
$game_temp.player_transferring=true
$game_temp.player_new_x=17
c($scene.transfer_player==:native_game_fixture_return)
c(record.empty?)
$game_map=Room.new(7101)
$game_temp.player_new_x=19
c(transit.arm(:ceremony,tx.call(:lobby_arena,7103)))
$game_temp.player_transferring=true
c($scene.transfer_player==:native_game_fixture_return)
c(record.size==1 && record.first[:native_map].equal?($game_map) && record.first[:at]==[7103,19,27,8])
c(verified==[:arm,:arm,:depart,:arrival])
c(!transit.install!)
# Exact layout seats: Route 5 east cap 83,14 / stand 82,14;
# Hulbury west cap 0,31 / arrival 1,31 facing into town.
$game_map=Room.new(7015)
$game_player.x,$game_player.y,$game_player.direction=[82,14,6]
h=->(target){tx.call(:route5_to_hulbury,7004).merge(target:target.freeze).freeze}
c(!transit.arm(:hulbury_approach,h.call([7004,1,31,6])))
hulbury_gate=true
c(!transit.arm(:hulbury_approach,h.call([7004,0,31,6])))
c(!transit.arm(:hulbury_approach,h.call([7004,1,31,4])))
$game_player.x=83
c(!transit.arm(:hulbury_approach,h.call([7004,1,31,6])))
$game_player.x=82
c(transit.arm(:hulbury_approach,h.call([7004,1,31,6])))
$game_temp.player_transferring=true
$game_temp.player_new_map_id=7004
$game_temp.player_new_x=1
$game_temp.player_new_y=31
$game_temp.player_new_direction=6
$game_player.y=13
c($scene.transfer_player==:native_game_fixture_return)
c(record.size==1)
$game_map=Room.new(7015)
$game_player.x,$game_player.y,$game_player.direction=[82,14,6]
c(transit.arm(:hulbury_approach,h.call([7004,1,31,6])))
$game_temp.player_transferring=true
c($scene.transfer_player==:native_game_fixture_return)
c(record.size==2 && record.last[:at]==[7004,1,31,6] &&
  record.last[:scope]==:hulbury_approach && record.last[:owner].equal?(owner))
puts "MAPID_GALAR_HULBURY_ROUTE5_ARRIVAL_SOURCE_OK mounted=false native=false"
puts "MAPID_GALAR_SIGNED_TRANSIT_SOURCE_FIXTURE_OK native=false installer=false"
