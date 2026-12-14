require_relative "../scripts/regions/GalarFirstGymMissionContacts"
m=BlueGalarFirstGymMissionContacts
$player=Struct.new(:id).new(123)
auth=Object.new
allowed=lambda{|_,_,r|r[:fixture].equal?(auth)}
apply=lambda{|_,_,r|r[:fixture].equal?(auth)}
cert=lambda{|**row|{map:7105,owner:123,fixture:auth}.merge(row)}
def c(x)
  raise "Physical gym authored source fixture failed" unless x
end
linked=lambda{|gym|m.bind(gym:gym,board:m::BOARDS[gym].dup,role:7105,player:$player,owner:123,auth:allowed,apply:apply)}
rooms=linked.call(:milo)
sheep=(1..20).to_a
c(!rooms.begin!({map:7105,owner:123,actor_ids:sheep}))
c(rooms.begin!(cert.call(actor_ids:sheep)))
c(!rooms.finish(cert.call))
m::GATES.each_with_index do |y,k|
  c(!rooms.wooloo(cert.call(event:99,gate:k+1,before:[13,y+2],after:[13,y+1])))
  sheep.each do |id|
    c(rooms.wooloo(cert.call(event:id,gate:k+1,before:[13,y+2],after:[13,y+1])))
  end
end
c(rooms.finish(cert.call)[:passes]==[sheep,sheep,sheep,sheep])
c(rooms.reset(cert.call))
c(!rooms.finish(cert.call))
water=linked.call(:nessa)
pin="d"*64
c(water.begin!(cert.call(lighthouse:true,circuit_pin:pin,initial_flow:[false,true])))
c(!water.valve(:red_1,cert.call(button: :red_1,at:[27,25],pin:pin,old:[false,true],new:[true,false],walkable_north:true)))
c(water.valve(:red_1,cert.call(button: :red_1,at:[20,29],pin:pin,old:[false,true],new:[true,false],walkable_north:true)))
c(!water.finish(cert.call(pin:pin,native_dry_exit:false)))
c(water.finish(cert.call(pin:pin,native_dry_exit:true))[:exact_circuit_solved])
fire=linked.call(:kabu)
c(fire.begin!(cert.call))
c(fire.catch_result(:litwick,cert.call(actor: :litwick,species: :LITWICK,native_battle:true,encounter_seq:1,outcome: :captured)))
c(!fire.catch_result(:litwick,cert.call(actor: :litwick,species: :LITWICK,native_battle:true,encounter_seq:1,outcome: :captured)))
c(!fire.catch_result(:vulpix,cert.call(actor: :vulpix,species: :VULPIX,native_battle:true,encounter_seq:2,outcome: :npc_ko)))
c(fire.catch_result(:vulpix,cert.call(actor: :vulpix,species: :VULPIX,native_battle:true,encounter_seq:2,outcome: :captured)))
c(!fire.finish(cert.call))
c(fire.catch_result(:sizzlipede,cert.call(actor: :sizzlipede,species: :SIZZLIPEDE,native_battle:true,encounter_seq:3,outcome: :player_ko)))
c(fire.finish(cert.call)[:complete])
puts "MAPID_GALAR_G03_GYM_MISSION_CONTACT_SOURCE_OK native=false installer=false"
