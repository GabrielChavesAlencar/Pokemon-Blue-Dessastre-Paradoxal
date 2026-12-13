require_relative "../scripts/regions/GalarLateGymStory"
require_relative "../scripts/regions/GalarWyndonFinale"
gym=BlueGalarLateGymStory
league=BlueGalarWyndonFinale
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(3)
$game_map=Struct.new(:map_id).new(7010)
owner=lambda{[$PokemonGlobal,$player,3,7]}
signed=Object.new
proof=lambda{|**data|{owner:3,starter:7,proof:signed}.merge(data)}
gym_gate=lambda{|_,_,r,_|r[:proof].equal?(signed)}
league_gate=lambda{|_,r,_|r[:proof].equal?(signed)}
g=gym.bind(owner:owner,edition: :shield,opal_badge:lambda{|_|true},marnie_win:lambda{|_|true},witness:gym_gate)
w=league.bind(owner:owner,edition: :shield,galar_eight_badges:lambda{|_|g.final_route_allowed?},verify:league_gate)
def c(value)
  raise "Galar late gym or Wyndon source fixture bypass" unless value
end
c(!w.observe(:arrival,proof.call(map:7010,kind: :native_arrival,route10_or_certified_train:true)))
[[ :circhester,:melony,{native_trap_room_variant: :shield,real_courses:[1,2,3]}],
 [ :piers,:piers,{native_blockers_cleared:true,side_entrance_witness:true}],
 [ :raihan,:raihan,{vault_three_real_duos:[:sebastian,:camilla,:aria]}]].each do |key,leader,data|
  i=proof.call(venue:gym::VENUE[key])
  c(g.observe(:mission,key,i.merge(data)))
  c(g.battle_rules(key,i)==["noDynamax",:All]) if key==:piers
  c(g.battle_rules(key,i)==["2v2"]) if key==:raihan
  p=gym::TRACK[leader]
  result=i.merge(real_battle:true,result:1,trainer:p.first(3),roster:gym::TEAMS[leader],
                 no_dynamax_both_sides:true,real_double:true)
  c(!g.observe(:leader,key,result.merge(result:2)))
  c(!g.observe(:leader,key,result.merge(no_dynamax_both_sides:false))) if key==:piers
  c(g.observe(:leader,key,result))
  c(!g.observe(:tm,key,i.merge(awarded:p.last)))
  c(g.observe(:badge,key,i.merge(awarded:p[3])))
  c(g.observe(:tm,key,i.merge(awarded:p.last)))
  if key==:circhester
    c(!g.circhester_done?)
    c(!g.observe(:post_circhester_hop,key,i.merge(hero_bath_hop:true,real_battle:true,result:1)))
    c(g.observe(:post_circhester_dinner,key,i.merge(sonia_and_hop_scene:true)))
    c(g.observe(:post_circhester_hop,key,i.merge(hero_bath_hop:true,real_battle:true,result:1)))
    c(g.circhester_done?)
  end
end
c(g.final_route_allowed?)
c(!w.champion?)
league::SCRIPT.each do |key,room,kind|
  $game_map.map_id=league::MAP.fetch(room)
  role=key==:finals_variant ? :wyndon_finals_allister : league::ROLES[key]
  packet=proof.call(map:$game_map.map_id,kind:kind,role:role,route10_or_certified_train:true,
                    result:1,native_trainer_battle:true,hop_is_distinct_native_ally:true,real_elevator_wins:3,
                    species: :ETERNATUS,ordinary_form_repelled:true,eternamax_scene:true,
                    sword_and_shield_allies:true,stock_capture:true,signed_cutscene_completed:true,
                    normal_champion_hall:true,actual_owner_party_review:true)
  c(w.next_event==key)
  c(!w.observe(key,packet.merge(skipped:true)))
  c(!w.observe(key,packet.merge(role: :wyndon_finals_bea))) if key==:finals_variant
  c(!w.observe(key,packet.merge(stock_capture:false))) if key==:eternamax_capture
  c(w.observe(key,packet))
  c(w.champion? == false || key==:hall_of_fame)
end
c(w.champion?)
puts "MAPID_GALAR_G05_G06_LATE_GYMS_AND_WYNDON_SOURCE_ONLY_OK native=false installer=false"
