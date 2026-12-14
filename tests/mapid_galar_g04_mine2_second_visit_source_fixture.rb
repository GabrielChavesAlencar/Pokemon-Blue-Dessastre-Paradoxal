require_relative "../scripts/regions/GalarMine2Story"
m=BlueGalarMine2Story
def ck(v);raise "Kabu second visit leaked progression" unless v;end
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(19)
$game_map=Struct.new(:map_id).new(7004)
owner=->{[$PokemonGlobal,$player,19,202]}
water=false
roles={hulbury:7004,mine:7027,outskirts:7028,motostoke:7002,hotel:7102}
bind=->{m.bind(owner:owner,roles:roles,water_badge:->(_){water},initial_species:->(_){:GROOKEY},verify:->(key,r,*_){r[:signed]==key})}
s=bind.call
def packet(k,kind,values={})
  {owner:19,starter:202,map:$game_map.map_id,kind:kind,signed:k}.merge(values)
end
entry=packet(:hulbury_to_mine,:physical_door,to:7027,native_contact:true)
ck(!s.travel_permitted?(:hulbury_to_mine,entry))
water=true
ck(s.travel_permitted?(:hulbury_to_mine,entry))
$game_map.map_id=7027
ck(!s.observe(:entered,packet(:entered,:native_arrival,from:7002,via: :hulbury_to_mine,arrival_checked:true)))
ck(s.observe(:entered,packet(:entered,:native_arrival,from:7004,via: :hulbury_to_mine,arrival_checked:true)))
out=packet(:mine_to_outskirts,:physical_door,to:7028,native_contact:true)
ck(!s.travel_permitted?(:mine_to_outskirts,out))
be=packet(:bede,:real_trainer_win,opponent: :mine2_bede,roster:BlueGalarMine2Story::BEDE,real_battle:true,result:2)
ck(!s.observe(:bede,be)&&s.observe(:bede,be.merge(result:1)))
yell=packet(:yell,:real_double_win,opponents:[:mine2_yell_a,:mine2_yell_b],foes:BlueGalarMine2Story::YELL,result:1,
  ally: :hop,battle_size:[2,2],ally_slots_distinct:true,ally_party_owner:60,player_initial_species: :GROOKEY,ally_party:[[:WOOLOO,22],[:CORVISQUIRE,21],[:DRIZZILE,24]],ally_species:[:WOOLOO,:CORVISQUIRE,:DRIZZILE])
ck(!s.observe(:yell,yell.merge(ally_party_owner:19))&&
   !s.observe(:yell,yell.merge(ally_party:yell[:ally_party].take(2)))&&
   !s.observe(:yell,yell.merge(ally_party:[[:WOOLOO,22],[:CORVISQUIRE,21],[:RABOOT,24]]))&&
   !s.observe(:yell,yell.merge(player_initial_species: :SOBBLE))&&s.observe(:yell,yell))
ck(s.observe(:kabu,packet(:kabu,:completed_scene,speaker: :kabu,contact: :mine2_south_training,completed:true)))
ck(s.travel_permitted?(:mine_to_outskirts,out)&&!s.kabu_mission_open?)
$game_map.map_id=7028
ck(s.observe(:outskirts,packet(:outskirts,:native_arrival,from:7027,via: :mine_to_outskirts,arrival_checked:true)))
$game_map.map_id=7002
ck(s.observe(:motostoke,packet(:motostoke,:native_arrival,from:7028,via: :outskirts_to_motostoke,arrival_checked:true)))
$game_map.map_id=7102
rest=packet(:second_rest,:native_sleep,visit: :after_mine2,real_heal:true,first_ceremony_stay:false)
ck(!s.observe(:second_rest,rest))
ck(s.observe(:marnie,packet(:marnie,:real_trainer_win,opponent: :second_budew_marnie,roster:BlueGalarMine2Story::MARNIE,real_battle:true,result:1)))
ck(!s.observe(:second_rest,rest.merge(first_ceremony_stay:true))&&s.observe(:second_rest,rest))
ck(!s.kabu_mission_open?)
ck(s.observe(:morning,packet(:morning,:completed_scene,speaker: :marnie,visit: :after_mine2,
  kabu_card_registered:true,burn_heals_offered:2,completed:true)))
ck(s.kabu_mission_open?)
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
s=bind.call
ck(s.kabu_mission_open?)
puts "MAPID_GALAR_G04_MINE2_SECOND_VISIT_SOURCE_OK native=false installer=false"
