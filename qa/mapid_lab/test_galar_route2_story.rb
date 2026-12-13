# Detached fixtures; no Story, Game.exe or product activation.
require_relative "../../scripts/regions/GalarRoute2Story"
S=BlueGalarRoute2Story
Player=Struct.new(:id); Map=Struct.new(:map_id,:events,:seal); Avatar=Struct.new(:x,:y,:direction)
Event=Struct.new(:name,:map_id,:x,:y,:trigger,:list); System=Struct.new(:map_interpreter)
Interpreter=Struct.new(:get_self) do
  def initialize(e,copy)
    super(e)
    @list=copy ? e.list.dup : e.list
  end
  def running?;true;end
end
class Bag
  attr_accessor :block
  def initialize;@n=5;end
  def quantity(key);raise unless key==:POKEBALL;@n;end
  def add_all(key,n);return false if @block;@n+=n;true;end
  def remove_all(key,n);@n-=n;true;end
end
def ok(x)
  raise "fixture failed at #{caller_locations(1,1).first.lineno}" unless x
end
CONTACTS=S::SCENE.keys.each_with_index.to_h do |key,i|
  [key,{id:33+i,xy:[i+4,6],approach:[i+4,7],direction:8,sha256:("d"*64)}]
end
def prepare(which,actual_fight,was_caught)
  $player=Player.new(77)
  $PokemonGlobal=Object.new
  $bag=Bag.new
  opts={
    contacts:CONTACTS,attest_map:proc{|map,mid,sig|map.equal?($actual)&&mid==$actual.map_id&&sig==$actual.seal},
    read_opening:proc{|meta|meta.equal?($PokemonGlobal) && {owner_id:77,starter_personal_id:245,starter:which,center_complete:true}},
    read_tutorial:proc{|o,_|{owner:o[2],starter_id:o[3],action: :leon_tutorial,outcome:was_caught ? :already_captured : :native_tutorial}},
    read_award:proc{|key,o,_|{owner:o[2],starter_id:o[3],action:key,
          outcome:{magnolia_chat: :native_conversation_healed,star: :native_star_received,band: :native_overnight_band_received}.fetch(key)}},
    read_hop:proc{|o,_|{owner:o[2],starter_id:o[3],action: :hop_outdoors,outcome:actual_fight,
         team:[[:WOOLOO,6],[:ROOKIDEE,5],[S::HOP.fetch(which),8]],cash:(actual_fight==1 ? 640 : 0),
         endorsement: :native_given}}}
  S.const_get(:Contract).new(**opts)
end
def contact(key,copy=false)
  mid,n,_=S::SCENE[key]
  b=CONTACTS[key]
  e=Event.new(n,mid,*b[:xy],0,[Object.new,Object.new])
  $actual=Map.new(mid,{b[:id]=>e},b[:sha256])
  $game_map=$actual
  $game_player=Avatar.new(*b[:approach],b[:direction])
  i=Interpreter.new(e,copy)
  $game_system=System.new(i)
  i
end
[[:GROOKEY,1,false],[:SCORBUNNY,2,true],[:SOBBLE,2,false]].each do |starter,decision,caught|
  c=prepare(starter,decision,caught)
  ok(!S.active && c.digest.size==64 && !c.may_board_train?)
  i=contact(:leon_tutorial,true)
  ok(c.progress!(:leon_tutorial,i)==:wrong_scene)
  i=contact(:leon_tutorial)
  ok(c.claim_leon_balls!(i)==:too_early)
  ok(c.progress!(:leon_tutorial,i)==:progressed && c.stage==:tutorial_finished)
  $bag.block=true
  ok(c.claim_leon_balls!(i)==:retry && $bag.quantity(:POKEBALL)==5)
  # Optional bag refusal must not block the main story.
  ok(c.progress!(:band,contact(:band))==:too_early)
  ok(c.progress!(:magnolia_chat,contact(:magnolia_chat))==:progressed && c.stage==:magnolia_healed && !c.may_leave_yard?)
  ok(c.progress!(:hop_outdoors,contact(:hop_outdoors))==:progressed && c.stage==:endorsed && c.may_leave_yard?)
  ok(c.progress!(:band,contact(:band))==:too_early)
  ok(c.progress!(:star,contact(:star))==:progressed && c.stage==:star_granted && !c.may_board_train?)
  ok(c.progress!(:band,contact(:band))==:progressed && c.may_board_train?)
  i=contact(:leon_tutorial)
  $bag.block=false
  ok(c.claim_leon_balls!(i)==:granted && $bag.quantity(:POKEBALL)==25)
  ok(c.claim_leon_balls!(i)==:already_done && c.progress!(:leon_tutorial,i)==:already_done)
  $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
  ok(c.stage==:band_ready && c.may_board_train?)
  $player.id=99
  ok(!c.may_board_train? && c.stage.nil?)
end
c=prepare(:GROOKEY,5,false)
ok(c.progress!(:leon_tutorial,contact(:leon_tutorial))==:progressed)
ok(c.progress!(:magnolia_chat,contact(:magnolia_chat))==:progressed)
ok(c.progress!(:hop_outdoors,contact(:hop_outdoors))==:retry && !c.may_leave_yard?)
puts "MAPID_GALAR_G02_R02_STORY_CONTRACT_OK starters=3 real_loss_can_progress=true optional_full_bag_retry=true no_aborted_battle=true native=false"
