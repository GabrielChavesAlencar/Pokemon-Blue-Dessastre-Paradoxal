require_relative "../scripts/regions/GalarHulburyRetaliateGift"
T=Struct.new(:id,:move,:field_use,:consumable,:pocket)
B=Struct.new(:inventory,:mode) do
  def quantity(k);inventory.fetch(k,0);end
  def add_all(k,n)
    return false if mode==:refuse
    inventory[k]=quantity(k)+n
    mode!=:partial
  end
  def remove_all(k,n)
    inventory[k]=quantity(k)-n
    true
  end
end
def ck(a);raise "Retaliate reward lost its guard" unless a;end
g=BlueGalarHulburyRetaliateGift
$player=Struct.new(:id).new(61)
$PokemonGlobal=Object.new
$game_map=Struct.new(:map_id).new(7300)
b=B.new({TM79:3},:refuse)
a=T.new(g::ITEM,:RETALIATE,3,false,9)
legacy=T.new(:TM79,:DARKPULSE,5,true,9)
eligible=false
owner=-> {[$PokemonGlobal,$player,$player.id,123]}
proof={role: :captains_table,map:7300,owner:61,starter:123}.freeze
r=g.bind(owner:owner,ready:->(_){eligible},verify_contact:->(p,_){p.equal?(proof)},bag:->(_){b},
  catalog:->(i){i==g::ITEM ? a : legacy})
ck(r.claim!(proof)==:closed)
eligible=true
ck(r.claim!(proof.dup.freeze)==:closed&&r.claim!(proof)==:retry&&!$PokemonGlobal.instance_variable_defined?(g::KEY))
b.mode=:partial
ck(r.claim!(proof)==:retry&&b.quantity(g::ITEM)==0&&!$PokemonGlobal.instance_variable_defined?(g::KEY))
b.mode=:normal
a.move=:DARKPULSE
ck(r.claim!(proof)==:closed&&b.quantity(g::ITEM)==0)
a.move=:RETALIATE
ck(r.claim!(proof)==:granted&&r.claim!(proof)==:already_claimed&&b.inventory=={TM79:3,g::ITEM=>1})
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
ck(r.claim!(proof)==:already_claimed&&b.quantity(g::ITEM)==1)
$game_map.map_id=7004
ck(r.claim!(proof)==:closed)
puts "MAPID_GALAR_G03_HULBURY_RETALIATE_GIFT_FIXTURE_OK bag_retry=true one_copy=true legacy_preserved=true native=false"
