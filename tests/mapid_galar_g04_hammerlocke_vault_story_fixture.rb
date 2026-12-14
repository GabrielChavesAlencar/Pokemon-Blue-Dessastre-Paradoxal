require_relative "../scripts/regions/GalarHammerlockeVaultStory"
Player=Struct.new(:id)
Room=Struct.new(:map_id)
Bag=Struct.new(:count,:capacity) do
  def quantity(_);count;end
  def add_all(_,n);return false if count+n>capacity;self.count+=n;true;end
  def remove_all(_,n);self.count-=n;true;end
end
$PokemonGlobal=Object.new
$player=Player.new(25)
$game_map=Room.new(7005)
starter=77
badge=false
signed=true
bag=Bag.new(0,0)
who=-> {[$PokemonGlobal,$player,$player.id,starter]}
story=BlueGalarHammerlockeVaultStory.bind(owner:who,badge:->(_){badge},
  verify:->(_,p,_o){signed&&p[:exact]==true},bag:->(_){bag})
p=->{{map:$game_map.map_id,owner:$player.id,starter:starter,complete:true,exact:true}.freeze}
def ck(x);raise "vault sequence marked wrongly" unless x;end
ck(!story.allow_vault?&&!story.finish!(:raihan,p.call))
badge=true
ck(!story.finish!(:sonia,p.call)&&!story.allow_route6?)
signed=false
ck(!story.finish!(:raihan,p.call))
signed=true
ck(story.finish!(:raihan,p.call)&&story.has_raihan_card?&&!story.allow_route6?)
ck(!story.finish!(:sonia,p.call))
$game_map=Room.new(7034)
ck(story.revive_reward!(p.call)==:blocked&&story.finish!(:sonia,p.call)&&story.allow_route6?)
ck(story.revive_reward!(p.call)==:retry&&bag.count==0&&story.allow_route6?)
bag.capacity=2
ck(story.revive_reward!(p.call)==:granted&&bag.count==2&&story.revive_reward!(p.call)==:blocked)
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
ck(story.allow_route6?)
starter=78
ck(!story.allow_route6?)
puts "MAPID_GALAR_G04_HAMMERLOCKE_VAULT_STORY_SOURCE_OK badge_gate=true full_bag_retry=true native=false"
