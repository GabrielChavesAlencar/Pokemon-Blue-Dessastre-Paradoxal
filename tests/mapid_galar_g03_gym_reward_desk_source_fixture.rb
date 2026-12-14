require_relative "../scripts/regions/GalarFirstThreeGyms"
require_relative "../scripts/regions/GalarFirstGymRewardDesk"
def ck(v);raise "gym reward scope failed" unless v;end
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(88)
$game_map=Struct.new(:map_id).new(7310)
i=Object.new
def i.running?;true;end
$game_system=Struct.new(:map_interpreter).new(i)
engine=BlueGalarFirstThreeGyms
owner=->{[$PokemonGlobal,$player,$player.id,44]}
seen=$PokemonGlobal
desk=nil
badge=engine.attach(owner:owner,prereq:->(*){true},witness:->(kind,g,p,who){
  return desk.witness?(kind,g,p,who) if kind==:tm_reward
  who.first.equal?(seen)&&p[:harness]==true
})
bag=Struct.new(:qty,:refuse) do
  def quantity(k);qty.fetch(k,0);end
  def add_all(k,n);return false if refuse;qty[k]=quantity(k)+n;true;end
  def remove_all(k,n);qty[k]=quantity(k)-n;true;end
end.new({TM36:2},true)
item=engine::REWARDS.fetch(:nessa)
kind=Struct.new(:id,:move,:field_use,:consumable)
tm=kind.new(item,:WHIRLPOOL,3,false)
legacy=kind.new(:TM36,:SLUDGEBOMB,5,true)
touch=true
desk=BlueGalarFirstGymRewardDesk.bind(owner:owner,badges:badge,signed_contact:->(gym,i,who){
  touch&&gym==:nessa&&who[2]==88&&$game_map.map_id==7310
},bag:->(_){bag},catalog:->(k){k==:TM36 ? legacy : tm})
proof={harness:true,owner:88,starter:44}
ck(desk.claim!(:nessa,i)==:closed)
ck(badge.observe(:mission,:milo,proof.merge(complete:true,passes:Array.new(4){(1..20).to_a})))
ck(badge.observe(:battle,:milo,proof.merge(result:1,trainer:engine::TRAINERS[:milo],roster:engine::TEAMS[:milo])))
ck(badge.observe(:badge,:milo,proof.merge(received:engine::BADGES[:milo])))
ck(badge.observe(:mission,:nessa,proof.merge(complete:true,lighthouse_contact:true,exact_circuit_solved:true)))
ck(badge.observe(:battle,:nessa,proof.merge(result:1,trainer:engine::TRAINERS[:nessa],roster:engine::TEAMS[:nessa])))
ck(desk.claim!(:nessa,i)==:closed)
ck(badge.observe(:badge,:nessa,proof.merge(received:engine::BADGES[:nessa])))
ck(desk.claim!(:nessa,i)==:retry&&!badge.reward?(:nessa)&&bag.quantity(item)==0&&bag.quantity(:TM36)==2)
bag.refuse=false
legacy.move=:WHIRLPOOL
ck(desk.claim!(:nessa,i)==:closed&&!badge.reward?(:nessa))
legacy.move=:SLUDGEBOMB
ck(desk.claim!(:nessa,i)==:granted&&badge.reward?(:nessa)&&bag.quantity(item)==1&&bag.quantity(:TM36)==2)
ck(desk.claim!(:nessa,i)==:already_claimed&&bag.quantity(item)==1)
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
ck(desk.claim!(:nessa,i)==:already_claimed&&bag.quantity(item)==1)
$game_map.map_id=7311
ck(desk.claim!(:nessa,i)==:closed)
puts "MAPID_GALAR_G03_GYM_REWARD_DESK_SOURCE_OK badge=true lobby=true whirlpool_unique=true retry=true native=false"
