require_relative "../scripts/regions/GalarRoute1EncounterSource"
m=BlueGalarRoute1EncounterSource
class FixedRoll
  def initialize(*n); @n=n; end
  def rand(_size); @n.shift; end
end
def proof(ok)
  raise "Galar Route 1 species or native event contract mismatch" unless ok
end
proof(m.pick(:hidden,FixedRoll.new(39,3))==[:SKWOVET,5])
proof(m.pick(:hidden,FixedRoll.new(40,0))==[:BLIPBUG,2])
proof(m.pick(:hidden,FixedRoll.new(70,1))==[:CATERPIE,3])
proof(m.pick(:hidden,FixedRoll.new(85,2))==[:GRUBBIN,4])
proof(m.pick(:hidden,FixedRoll.new(95,3))==[:HOOTHOOT,5])
proof(m.pick(:visible,FixedRoll.new(50,3))==[:ROOKIDEE,6])
proof(m.pick(:visible,FixedRoll.new(80,0))==[:WOOLOO,3])
proof(m.pick(:visible,FixedRoll.new(95,2))==[:NICKIT,5])
proof(m.pick(:fishing,FixedRoll.new(0,0)).nil?)
$PokemonGlobal=Object.new
$player=Object.new
$game_map=Struct.new(:map_id).new(7011)
$game_player=Struct.new(:x,:y).new(5,3)
grass=(1..7).to_a.product((1..6).to_a)
granted=false
seal=Object.new
x=m.bind(art_sha:"a"*64,grass:grass,owner:lambda{Object.new},
         ready:lambda{|_,_,_|granted},authenticate:lambda{|_,r,_,_,_|r[:signed].equal?(seal)},
         terrain:lambda{|_,at|grass.include?(at) ? :TallGrass : :Grass})
st={from:[4,3],to:[5,3],stock_rate_selected:true,stock_repel_allowed:true,native_step:2,signed:seal}
proof(x.hidden_step(st,FixedRoll.new(0,0)).nil?)
granted=true
proof(x.hidden_step(st.merge(from:[5,3]),FixedRoll.new(0,0)).nil?)
proof(x.hidden_step(st.merge(stock_repel_allowed:false),FixedRoll.new(0,0)).nil?)
proof(x.hidden_step(st,FixedRoll.new(0,0))==[:SKWOVET,2])
proof(x.hidden_step(st,FixedRoll.new(0,0)).nil?)
a={at:[5,3],stock_visible_candidate:true,actor_id:706,signed:seal}
whole=x.visible_offer(a,FixedRoll.new(95,0))
proof(whole && whole[:species]==:NICKIT)
proof(x.visible_offer(a,FixedRoll.new(95,0)).nil?)
proof(x.visible_touch(whole,a.merge(actor_id:707)).nil?)
proof(x.visible_touch(whole,a)==[:NICKIT,3])
proof(x.visible_touch(whole,a).nil?)
$game_map.map_id=347
proof(x.hidden_step(st.merge(native_step:3),FixedRoll.new(0,0)).nil?)
puts "MAPID_GALAR_G01B_ROUTE1_AUTHORED_WEIGHTS_SOURCE_OK native=false installer=false"
