require_relative "../scripts/regions/GalarWyndonOpponentProof"
module GameData
  Trainer=Struct.new(:id,:name)
end
NPCTrainer=Struct.new(:trainer_type,:name,:version)
Battle=Struct.new(:decision,:opponent,:sides) do
  def pbSideSize(i);sides.fetch(i);end
end
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(130)
$game_map=Struct.new(:map_id).new(7036)
owner=-> {[$PokemonGlobal,$player,$player.id,2177].freeze}
saved=owner.call
starter=:GROOKEY
by_identity={saved.first=>starter}
actual={}
catalog=->(key){GameData::Trainer.new(key,key[1])}
attest=->(beat,rule,template,b,f,r,id){
  grant=actual.delete(r[:seal])
  grant==[beat,b,f,id,template.id]
}
def check(v);raise "wrong Cup opponent witness result" unless v;end
gu=->(ed){BlueGalarWyndonOpponentProof.prepare(edition:ed,owner:owner,original_starter:->(id){by_identity[id[0]]},
  catalog:catalog,battle_attestation:attest)}
sword=gu.call(:sword)
shield=gu.call(:shield)
prove=->(key,class_guard,pick=nil){
  r=class_guard.expected(key)
  picked=pick||r[:key]
  fighter=NPCTrainer.new(*picked)
  b=Battle.new(1,[fighter],[1,1])
  token=Object.new
  actual[token]=[key,b,fighter,saved,r[:key]]
  {seal:token,map:$game_map.map_id,role:r[:role],catalog_key:r[:key],owner:saved[2],starter:saved[3],
   result:1,native_trainer_battle:true,native_battle:b,native_opponent:fighter}
}
[:semifinal_hop,:champion_leon].each do |key|
  [:GROOKEY,:SCORBUNNY,:SOBBLE].each_with_index do |choice,index|
    by_identity[saved.first]=choice
    expect=sword.expected(key)
    check(expect[:key].last==index)
    wrong=expect[:key].first(2)+[(index+1)%3]
    check(!sword.valid_win?(key,prove.call(key,sword,wrong),saved))
    p=prove.call(key,sword)
    check(sword.valid_win?(key,p,saved)&&!sword.valid_win?(key,p,saved))
  end
end
check(sword.expected(:finals_variant)[:role]==:wyndon_finals_bea)
check(shield.expected(:finals_variant)[:role]==:wyndon_finals_allister)
check(!sword.valid_win?(:finals_variant,prove.call(:finals_variant,sword,shield.expected(:finals_variant)[:key]),saved))
check(!shield.valid_win?(:finals_variant,prove.call(:finals_variant,shield,sword.expected(:finals_variant)[:key]),saved))
p=prove.call(:finals_raihan,sword)
p[:native_battle].sides=[2,2]
check(!sword.valid_win?(:finals_raihan,p,saved))
p=prove.call(:finals_raihan,sword)
p[:native_battle].opponent=[p[:native_opponent].dup]
check(!sword.valid_win?(:finals_raihan,p,saved))
p=prove.call(:finals_raihan,sword)
p[:native_battle].decision=2
check(!sword.valid_win?(:finals_raihan,p,saved))
p=prove.call(:finals_variant,sword);$PokemonGlobal=Object.new
check(!sword.valid_win?(:finals_variant,p,saved))
puts "MAPID_GALAR_G06_CUP_OPPONENT_IDENTITY_FIXTURE_OK starter_variants=6 editions=2 weather=false dynamax=false native=false"
