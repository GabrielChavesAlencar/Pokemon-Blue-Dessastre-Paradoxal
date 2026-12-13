require_relative "../scripts/regions/GalarPostgameStory"
m=BlueGalarPostgameStory
$game_map=Struct.new(:map_id).new(7022)
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(3)
owner=lambda{[$PokemonGlobal,$player,3,7]}
signed=Object.new
pokemon={88=>:ZACIAN,99=>:ZAMAZENTA}
approved=lambda{|_,w,_,_|w[:signed].equal?(signed)}
champ=false
a={map_id:7090,digest:"a"*64,anchor:[9,9]}
s=m.bind(owner:owner,edition: :sword,champion:lambda{|_|champ},summit:a,
         witness:approved,owns:lambda{|_,species,id|pokemon[id]==species})
def c(ok)
  raise "Galar postgame fixture granted access before signed story receipts" unless ok
end
p=lambda{|**data|{owner:3,starter:7,map_id:$game_map.map_id,signed:signed}.merge(data)}
fight=lambda{|role|p.call(result:1,role:role,native_trainer_battle:true)}
c(!s.event(:weald_hop,fight.call(:weald_hop)))
champ=true
c(s.event(:weald_hop,fight.call(:weald_hop)))
c(!s.event(:weald_brother,fight.call(:shielbert_weald)))
c(s.event(:weald_brother,fight.call(:sordward_weald)))
m::FIRST.each do |gym,mon|
  c(s.event(:first_stadium,p.call(stadium:gym,species:mon,result:1,native_dynamax_outbreak:true)))
end
$game_map.map_id=7024
c(s.event(:lab_pair,fight.call(:wedgehurst_two_brothers).merge(hop_is_native_ally:true)))
m::SECOND_SHARED.merge(m::SECOND_VARIANT[:sword]).each do |gym,mon|
  c(s.event(:second_stadium,p.call(stadium:gym,species:mon,result:1,native_dynamax_outbreak:true)))
end
c(s.event(:ballonlea_bede,fight.call(:ballonlea_postgame_bede)))
$game_map.map_id=7035
c(s.event(:plant_brother,fight.call(:shielbert_plant)))
$game_map.map_id=7090
site=p.call(anchor:[9,9],site_digest:a[:digest])
c(!s.event(:calm_opposite,site.merge(species: :ZAMAZENTA,native_wild_win:true,stock_capture:true)))
c(s.event(:calm_opposite,site.merge(species: :ZAMAZENTA,native_wild_win:true,stock_capture:false)))
title=site.merge(species: :ZACIAN,personal_id:88,stock_capture:true,caught_here_after_normal_battle:true)
c(s.event(:primary_catch,title))
other=title.merge(species: :ZAMAZENTA,personal_id:99)
c(!s.event(:complement_catch,other))
c(!s.complement_available?)
$game_map.map_id=7022
c(s.event(:weald_hop_final,fight.call(:weald_hop_final)))
$game_map.map_id=7090
c(!s.event(:summit_revisit,site.merge(native_return_after_leaving:false)))
c(s.event(:summit_revisit,site.merge(native_return_after_leaving:true)))
c(s.complement_available?)
c(!s.event(:complement_catch,other.merge(personal_id:88)))
c(s.event(:complement_catch,other))
c(!s.complement_available?)
c(!s.event(:complement_catch,other))
puts "MAPID_GALAR_G07_OUTBREAK_AND_SEPARATE_LEGENDARY_REVISIT_SOURCE_OK native=false installer=false"
