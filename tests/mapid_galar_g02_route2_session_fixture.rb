# Exercise the authored opening callbacks against exact actor shapes.
# The battle cap is a fixture, not native gameplay evidence.
require "digest"
require_relative "../scripts/regions/GalarRoute2Story"
require_relative "../scripts/regions/GalarRoute2Session"
S=BlueGalarRoute2Story
Ply=Struct.new(:id,:party)
Mon=Struct.new(:personalID,:species,:hp,:totalhp,:status) do
  def heal;self.hp=totalhp;self.status=:NONE;end
end
Avatar=Struct.new(:x,:y,:direction)
Map=Struct.new(:map_id,:events,:pin)
Actor=Struct.new(:id,:name,:map_id,:x,:y,:trigger,:list)
System=Struct.new(:map_interpreter)
Iface=Struct.new(:get_self) do
  def initialize(a);super(a);@list=a.list;end
  def running?;true;end
end
class Bag
  attr_accessor :reject
  def initialize;@n=Hash.new(0);end
  def quantity(k);@n[k];end
  def add_all(k,n);return false if @reject;@n[k]+=n;true;end
  def remove_all(k,n);@n[k]-=n;true;end
end
module BlueGalarApprovedOpening
  def self.starter_receipt
    {owner_id:21,personal_id:432,species: :SOBBLE}
  end
end
class Opening
  attr_accessor :ready
  def route2_ready?;@ready==true;end
end
class FakeBattleBridge
  def initialize(auth);@auth=auth;end
  def outcome(o,i)
    return nil unless @auth.call($game_map,i,o)
    {action: :hop_outdoors,owner:o[2],starter_id:o[3],outcome:2,team:[[:WOOLOO,6],[:ROOKIDEE,5],[:SCORBUNNY,8]],
      cash:0,endorsement: :native_given}
  end
end
module BlueGalarRoute2HopCheckpoint
  PINS={}.freeze
  def self.active;@active;end
  def self.configure!(revision:,authenticate:)
    raise unless PINS.key?(revision)
    @active=FakeBattleBridge.new(authenticate)
  end
end
class GiftBridge
  def initialize(auth,stage);@auth,@stage=auth,stage;end
  def receive(k,o,i)
    return nil unless @auth.call($game_map,i,o)
    return {action:k,owner:o[2],starter_id:o[3],outcome: :native_star_received} if k==:star&&@stage.call==:endorsed
    return nil unless k==:band&&@stage.call==:star_granted
    $bag.add_all(:BLUE_GALAR_DYNAMAXBAND,1)
    {action:k,owner:o[2],starter_id:o[3],outcome: :native_overnight_band_received}
  end
end
module BlueGalarRoute2AfterBattle
  PINS={}.freeze
  def self.active;@active;end
  def self.configure!(revision:,authenticate:,chapter_stage:)
    raise unless PINS.key?(revision)
    @active=GiftBridge.new(authenticate,chapter_stage)
  end
end
def pbMessage(_,*options);options.empty? ? nil : $choice;end
def ck(ok);raise "fixture failed at #{caller_locations(1,1).first.lineno}" unless ok;end
ROWS=BlueGalarRoute2Session::IDS.each_with_index.to_h do |(key,id),i|
  [key,{id:id,map:S::SCENE.fetch(key).first,xy:[i+4,6],approach:[i+4,7],direction:8,sha256:"b"*64}]
end
def scene(k)
  r=ROWS.fetch(k)
  e=Actor.new(r[:id],S::SCENE.fetch(k)[1],r[:map],*r[:xy],0,[Object.new,Object.new])
  $game_map=Map.new(r[:map],{r[:id]=>e},r[:sha256])
  $game_player=Avatar.new(*r[:approach],r[:direction])
  i=Iface.new(e)
  $game_system=System.new(i)
  i
end
route=ROWS.map{|k,r|[k,r[:map],r[:id],*r[:xy],*r[:approach],r[:direction],r[:sha256]].join(",")}.sort
pin=Digest::SHA256.hexdigest("galar:route2:story:v1\n"+route.join("\n"))
[[S,:REVISION_PINS],[BlueGalarRoute2HopCheckpoint,:PINS],[BlueGalarRoute2AfterBattle,:PINS]].each do |m,k|
  m.send(:remove_const,k);m.const_set(k,{pin=>pin}.freeze)
end
opening=Opening.new
safe=true
ch=BlueGalarRoute2Session.prepare(revision:pin,contacts:ROWS,opening_chapter:proc{opening},
  isolated:proc{safe},attest:proc{|m,i,h|m.equal?($game_map)&&m.map_id==i&&m.pin==h})
ck(ch&&ch.mount!&&S.active)
$PokemonGlobal=Object.new; $player=Ply.new(21,[Mon.new(432,:SOBBLE,3,20,:POISON)])
$bag=Bag.new
a=S.active
ck(a.progress!(:leon_tutorial,scene(:leon_tutorial))==:wrong_scene)
opening.ready=true
$choice=1
ck(a.progress!(:leon_tutorial,scene(:leon_tutorial))==:retry&&a.stage==:before_tutorial&&$bag.quantity(:POKEBALL)==0)
$choice=0; $bag.reject=true
ck(a.progress!(:leon_tutorial,scene(:leon_tutorial))==:progressed&&$bag.quantity(:POKEBALL)==0)
$bag.reject=false
ck(a.progress!(:leon_tutorial,scene(:leon_tutorial))==:already_done&&$bag.quantity(:POKEBALL)==20)
ck(a.progress!(:leon_tutorial,scene(:leon_tutorial))==:already_done&&$bag.quantity(:POKEBALL)==20)
ck(a.progress!(:magnolia_chat,scene(:magnolia_chat))==:progressed&&$player.party[0].hp==20&&$player.party[0].status==:NONE)
ck(ch.band_receipt($PokemonGlobal).nil?&&a.progress!(:band,scene(:band))==:too_early)
ck(a.progress!(:hop_outdoors,scene(:hop_outdoors))==:progressed)
ck(a.progress!(:star,scene(:star))==:progressed)
ck(a.progress!(:band,scene(:band))==:progressed&&ch.band_receipt($PokemonGlobal)[:starter_personal_id]==432)
safe=false
ck(ch.band_receipt($PokemonGlobal).nil?)
puts "MAPID_GALAR_G02_ROUTE2_SESSION_SOURCE_OK tutorial_retry=true heal=true band_receipt=true native=false"
