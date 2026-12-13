require_relative "../scripts/regions/GalarRoute1EncounterSource"
require_relative "../scripts/regions/GalarRoute1VisibleActors"
m=BlueGalarRoute1EncounterSource
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(17)
$game_map=Struct.new(:map_id).new(7011)
$game_player=Struct.new(:x,:y).new(4,4)
current=lambda{[$PokemonGlobal,$player,17,20]}
seal=Object.new
native=Object.new
grass=(1..7).to_a.product((1..6).to_a)
class R01FixtureRoll
  def rand(_n);0;end
end
def ck(x); raise "Visible Route 1 actor failed the signed source fixture" unless x;end
src=m.bind(art_sha:"d"*64,grass:grass,owner:current,ready:lambda{|*_|true},
           authenticate:lambda{|_,r,_,_,_|r[:seal].equal?(seal)},
           terrain:lambda{|_,p|grass.include?(p) ? :TallGrass : :Grass})
shown=[]
removed=[]
battles=[]
repel=false
gate=lambda{|kind,*args|kind!=:stock_visible_repel_ok || !repel}
v=BlueGalarRoute1VisibleActors.bind(authored:src,owner:current,spawn_gate:gate,
   publish:lambda{|t,s|shown<<[t,s];native},erase:lambda{|n,_|removed<<n;true},
   battle:lambda{|pick,_,_|battles<<pick; true})
r={at:[5,4],actor_id:92,event_set_preserved:true,seal:seal}
ck(!v.tick(r.merge(event_set_preserved:false),R01FixtureRoll.new))
ck(v.tick(r,R01FixtureRoll.new))
ck(shown.size==1 && battles.empty?)
ck(!v.contact(r.merge(native_actor:native)))
ck(!v.tick(r,R01FixtureRoll.new))
$game_player.x=5
repel=true
ck(!v.contact(r.merge(native_actor:native)))
ck(battles.empty? && removed.empty?)
repel=false
ck(v.contact(r.merge(native_actor:native)))
ck(battles==[[:SKWOVET,3]] && removed==[native])
ck(!v.contact(r.merge(native_actor:native)))
ck(v.tick(r,R01FixtureRoll.new))
$game_map=Struct.new(:map_id).new(347)
ck(!v.tick(r,R01FixtureRoll.new))
ck(removed.length==2 && battles.length==1)
puts "MAPID_GALAR_G01B_ROUTE1_VISIBLE_LAYER_SOURCE_OK native=false installer=false"
