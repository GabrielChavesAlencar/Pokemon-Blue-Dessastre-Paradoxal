require_relative "../scripts/regions/GalarRoute5Story"
m=BlueGalarRoute5Story
class Route5User
  def self.model(id); Struct.new(:id).new(id);end
end
class Route5TestBag
  attr_accessor :full,:count
  def initialize;@full=false;@count=0;end
  def quantity(item); raise unless item==:REVIVE;@count;end
  def add_all(item,n);return false if @full;@count+=n;true;end
  def remove_all(item,n);@count-=n;true;end
end
def ck(ok);raise "Route 5 story changed out of order, on loss, or for another save" unless ok;end
def ticket(extra={}); {map:$game_map.map_id,owner:513,starter:122,key:$expected}.merge(extra);end
def victory(roster,decision=1)
  ticket(result:decision,kind: :real_trainer_result, opponent:$expected,single:true,roster:roster)
end
$game_map=Struct.new(:map_id).new(7003)
$player=Route5User.model(513)
$PokemonGlobal=Object.new
bike=:absent
gift=0
badge=false
starter=:SOBBLE
b=Route5TestBag.new
ledger=m.bind(owner:-> { [$PokemonGlobal,$player,$player.id,122,starter] },
  grass_badge:->(_){badge},verify_contact:->(k,r,_){ k==$expected&&r[:key]==k },
  bike_status:->(_){bike},grant_land:->(*_){gift+=1;bike=:land;true},bag:->(_){b})
$expected=:enter
ck(!ledger.enter_from_turffield?(ticket(to:7015,kind: :physical_door)))
badge=true
ck(ledger.enter_from_turffield?(ticket(to:7015,kind: :physical_door)))
$game_map.map_id=7015
$expected=:leave
ck(!ledger.leave?(7004,ticket(to:7004,kind: :physical_door))&&ledger.leave?(7003,ticket(to:7003,kind: :physical_door)))
$expected=:yell_second
ck(!ledger.battle!(:yell_second,victory(m::SECOND))&&ledger.pending==:yell_first)
$expected=:yell_first
ck(!ledger.battle!(:yell_first,victory(m::FIRST,2))&&ledger.pending==:yell_first)
ck(ledger.battle!(:yell_first,victory(m::FIRST))&&!ledger.battle!(:yell_first,victory(m::FIRST)))
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
ck(ledger.pending==:yell_second)
$expected=:yell_second
ck(ledger.battle!(:yell_second,victory(m::SECOND)))
$expected=:doctor
ck(ledger.doctor!(ticket(kind: :real_action))==:granted_land&&gift==1&&bike==:land)
ck(ledger.doctor!(ticket(kind: :real_action))==:not_ready&&gift==1)
$expected=:hop
ck(!ledger.battle!(:hop,victory(m::HOP+[[:DRIZZILE,0,21,0]])))
ck(ledger.battle!(:hop,victory(m::HOP+[[:RABOOT,0,21,0]])))
$expected=:revive
b.full=true
ck(ledger.revive!(ticket(kind: :real_action))==:retry&&b.count==0)
$expected=:leave
ck(ledger.leave?(7004,ticket(to:7004,kind: :physical_door)))
$expected=:revive
b.full=false
ck(ledger.revive!(ticket(kind: :real_action))==:granted&&b.count==1)
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
ck(ledger.revive!(ticket(kind: :real_action))==:taken&&b.count==1)
$player.id=512
ck(ledger.revive!(ticket(kind: :real_action))==:not_ready)
m::STARTERS.each do |player_species,hop_species|
  $player.id=513
  $PokemonGlobal=Object.new
  starter=player_species
  bike=:water
  $expected=:yell_first
  ck(ledger.battle!(:yell_first,victory(m::FIRST)))
  $expected=:yell_second
  ck(ledger.battle!(:yell_second,victory(m::SECOND)))
  $expected=:doctor
  ck(ledger.doctor!(ticket(kind: :real_action))==:already_owned && bike==:water && gift==1)
  $expected=:hop
  ck(ledger.battle!(:hop,victory(m::HOP+[[hop_species,0,21,0]])))
end
puts "MAPID_GALAR_G03_ROUTE5_STORY_SOURCE_OK yell=2 bike=land hop=3_variants revive_retry=true native=false"
