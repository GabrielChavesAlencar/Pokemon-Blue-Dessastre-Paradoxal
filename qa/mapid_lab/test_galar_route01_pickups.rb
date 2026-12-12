# G01H isolated contract tests; ALL map/event coordinates below are test-only.
require "base64"
require "open3"
require_relative "../../scripts/regions/GalarApprovedOpening"
require_relative "../../scripts/regions/GalarRoute01Pickups"

H = BlueGalarRoute01Pickups
B = BlueGalarApprovedOpening
REV = "a"*64
REF = {
  south_potion: {id: 98,xy: [3,7],approach: [3,8],direction: 8}.freeze,
  east_paralyze_heal: {id: 219,xy: [12,5],approach: [11,5],direction: 6}.freeze
}.freeze
T = Struct.new(:id)
E = Struct.new(:name,:map_id,:x,:y,:trigger,:list)
MapScene = Struct.new(:map_id,:width,:height,:events,:revision)
Position = Struct.new(:x,:y,:direction)
Engine = Struct.new(:map_interpreter)
class Interpreter
  attr_accessor :active
  def initialize(event,exact_list=true)
    @event = event
    @active = true
    @list = exact_list ? event.list : event.list.dup
  end
  def running?; @active; end
  def get_self; @event; end
end
class FixtureBag
  attr_accessor :mode,:calls
  attr_reader :counts
  def initialize(counts={:POTION=>3,:PARALYZEHEAL=>1})
    @counts,@mode,@calls = counts,:accept,0
  end
  def quantity(item); @counts.fetch(item,0); end
  def add_all(item,n)
    @calls += 1
    if @mode == :refuse; return false; end
    partial = (@mode == :partial) ? n-1 : n
    if @mode == :lie; return true; end
    @counts[item] = quantity(item)+partial
    if @mode == :throw_after_add; raise "fixture helper raised"; end
    @mode != :partial
  end
  def remove_all(item,n)
    return false if quantity(item) < n
    @counts[item] = quantity(item)-n
    true
  end
end
module GameData
  module Item
    def self.try_get(item)
      [:POTION,:PARALYZEHEAL].include?(item)
    end
  end
end

def check(ok,why)
  raise why unless ok
end
def rejection(why, kind=StandardError)
  begin
    yield
  rescue kind
    return
  end
  raise "should have failed: #{why}"
end
def fixture_scene
  $game_map = MapScene.new(7011,30,26,{},REV)
  REF.each do |k,r|
    $game_map.events[r[:id]] = E.new(H::ITEM_SPECS.fetch(k)[:event_name],7011,*r[:xy],0,[Object.new,Object.new])
  end
  $active_runtime_map = $game_map
end
def fresh
  $player = T.new(7777)
  $PokemonGlobal = Object.new
  $bag = FixtureBag.new
  fixture_scene
end
def enter(key,exact_list=true)
  p = REF.fetch(key)
  e = $game_map.events.fetch(p[:id])
  i = Interpreter.new(e,exact_list)
  $game_player = Position.new(*p[:approach],p[:direction])
  $game_system = Engine.new(i)
  i
end
def contract(bindings=REF)
  H.const_get(:Contract).new(revision: REV,bindings: bindings,
    attest_scene: proc { |map,sha,b| map.equal?($active_runtime_map) && map.revision==sha &&
      b.keys == REF.keys && b.values.map { |q| q[:id] } == REF.values.map { |q| q[:id] } },
    read_weald_receipt: proc { |m| m.instance_variable_get(:@fixture_post_weald_milestone) })
end
def starter!
  s = {schema:1,owner_id:$player.id,phase: :granted,
       starter:{slot:B::SLOT,species: :GROOKEY,level:5,personal_id:8877,owner_id:$player.id}}
  $PokemonGlobal.instance_variable_set(B::STATE_IVAR,s)
  check(B.phase == :granted && B.starter_receipt[:personal_id] == 8877,"the G01B shape must stay real")
end
def weald!(properties={})
  m = {schema:1,milestone:H::WEALD_MILESTONE,owner_id:$player.id,starter_personal_id:8877}.merge(properties)
  $PokemonGlobal.instance_variable_set(:@fixture_post_weald_milestone,m)
end

if ARGV.first == "cold"
  $PokemonGlobal,$player,counts = Marshal.load(Base64.strict_decode64(ARGV.fetch(1)))
  $bag = FixtureBag.new(counts)
  fixture_scene
  passed = contract
  expected = ARGV.fetch(2).to_sym
  check(passed.claim!(:south_potion,enter(:south_potion)) == :already_taken, "cold Potion duplicated")
  check(passed.picked_up?(:east_paralyze_heal) == (expected == :already_taken), "cold state grouped items")
  check(passed.claim!(:east_paralyze_heal,enter(:east_paralyze_heal)) == expected,"cold Paralyze Heal contract")
  check($bag.quantity(:POTION)==4 && $bag.quantity(:PARALYZEHEAL)==3,"cold real bag counts")
  check($bag.calls == (expected == :granted ? 1 : 0),"cold attempted denied grant")
  puts "MAPID_GALAR_G01H_COLD_FIXTURE_OK east=#{expected}"
  exit
end

check(H::REVISION_PINS.empty? && !H::WOOLOO_POLICY[:live_barrier],"draft was accidentally activated")
check(H.claim!(:south_potion,nil) == :unmounted && !H.picked_up?(:south_potion),"no default route changes")
rejection("no validated revision",ArgumentError) do
  H.configure!(revision:REV,binding_sha256:"b"*64,bindings:REF,attest_scene:proc{},read_weald_receipt:proc{})
end
rejection("shared eid despite different coordinates",ArgumentError) do
  contract(REF.merge(east_paralyze_heal: REF[:east_paralyze_heal].merge(id:98)))
end
rejection("shared approach",ArgumentError) do
  contract(REF.merge(east_paralyze_heal: {id:999,xy:[4,8],approach:[3,8],direction:6}))
end
rejection("outside the map's boundary",ArgumentError) do
  contract(REF.merge(east_paralyze_heal:{id:5,xy:[17,0],approach:[17,1],direction:8}))
end

fresh
c=contract
check(c.binding_digest.match?(/\A[0-9a-f]{64}\z/) && c.binding_digest == contract(REF.dup).binding_digest,"non-stable binding checksum")
p=enter(:south_potion)
weald!
check(c.claim!(:south_potion,p)==:not_ready && $bag.calls==0,"Weald flag without G01B receipt")
$PokemonGlobal.remove_instance_variable(:@fixture_post_weald_milestone)
starter!
check(c.claim!(:south_potion,p)==:not_ready && $bag.calls==0,"starter alone implies Weald")
weald!(owner_id: 77)
check(c.claim!(:south_potion,p)==:not_ready,"cross-owner milestone")
weald!(starter_personal_id: 9988)
check(c.claim!(:south_potion,p)==:not_ready,"cross-save starter milestone")
weald!(milestone:"visited_weald")
check(c.claim!(:south_potion,p)==:not_ready,"a mere visit to the map counts")
weald!(:schema=>1.0)
check(c.claim!(:south_potion,p)==:not_ready,"coerced schema")
weald!
wrong_contacts = [
  proc { [nil,:south_potion] },
  proc { [enter(:east_paralyze_heal),:south_potion] },
  proc { [enter(:south_potion,false),:south_potion] },
  proc { x=enter(:south_potion); x.active=false; [x,:south_potion] },
  proc { x=enter(:south_potion); $game_player.direction=2; [x,:south_potion] },
  proc { x=enter(:south_potion); $game_player.x+=1; [x,:south_potion] },
  proc { x=enter(:south_potion); $game_map.events[98].trigger=1; [x,:south_potion] },
  proc { x=enter(:south_potion); $game_map.events[98].name="clone"; [x,:south_potion] },
  proc { x=enter(:south_potion); $game_map.events[98].map_id=7001; [x,:south_potion] },
  proc { x=enter(:south_potion); $game_map.revision="different"; [x,:south_potion] },
  proc { x=enter(:south_potion); $game_map=$game_map.dup; [x,:south_potion] },
  proc { [enter(:south_potion),:wrong_key] }
]
wrong_contacts.each do |f|
  fixture_scene
  i,k=f.call
  check(c.claim!(k,i)==:wrong_contact && $bag.calls==0,"non-Action or wrong native revision accepted")
end
fixture_scene
p=enter(:south_potion)
$bag.mode=:refuse
check(c.claim!(:south_potion,p)==:bag_refused && !c.picked_up?(:south_potion),"Bag refusal consumed item")
check(!$PokemonGlobal.instance_variable_defined?(H::STATE_IVAR) && $bag.quantity(:POTION)==3,"Bag refusal committed state")
$bag.mode=:lie
rejection("helper claims success with no insert"){ c.claim!(:south_potion,p) }
check(!c.picked_up?(:south_potion),"false success minted receipt")
$bag.mode=:accept
check(c.claim!(:south_potion,p)==:granted && c.picked_up?(:south_potion),"Potion not durably granted")
check($bag.quantity(:POTION)==4 && $bag.quantity(:PARALYZEHEAL)==1 && !c.picked_up?(:east_paralyze_heal),"Potion and Paralyze Heal conflated")

fixture_scene
check(c.claim!(:south_potion,enter(:south_potion))==:already_taken,"reentry respawned Potion")
i=enter(:east_paralyze_heal)
$bag.mode=:partial
rejection("partial two-item grant") { c.claim!(:east_paralyze_heal,i) }
check($bag.quantity(:PARALYZEHEAL)==1 && !c.picked_up?(:east_paralyze_heal),"partial grant not rolled back")
$bag.mode=:throw_after_add
rejection("exception after adding") { c.claim!(:east_paralyze_heal,i) }
check($bag.quantity(:PARALYZEHEAL)==1 && !c.picked_up?(:east_paralyze_heal),"failed helper not rolled back")
def cold!(expected)
  data=Base64.strict_encode64(Marshal.dump([$PokemonGlobal,$player,$bag.counts]))
  out,status=Open3.capture2e(RbConfig.ruby,__FILE__,"cold",data,expected.to_s)
  print out
  check(status.success?, "cold test failed: #{out}")
end
cold!(:granted)
$bag.mode=:accept
check(c.claim!(:east_paralyze_heal,i)==:granted && $bag.quantity(:PARALYZEHEAL)==3 && c.picked_up?(:east_paralyze_heal),"full independent grant failed")
cold!(:already_taken)
receipt=$PokemonGlobal.instance_variable_get(H::STATE_IVAR)
$PokemonGlobal.instance_variable_set(H::STATE_IVAR,receipt.merge(items: receipt[:items].merge(42 => {})))
check(c.claim!(:east_paralyze_heal,i)==:bad_state && !c.picked_up?(:east_paralyze_heal),"corrupt receipt silently reset")
$PokemonGlobal.instance_variable_set(H::STATE_IVAR,receipt.merge(owner_id:661))
check(c.claim!(:east_paralyze_heal,i)==:bad_state && $bag.quantity(:PARALYZEHEAL)==3,"owner mismatch minted item")
puts "MAPID_GALAR_G01H_ROUTE01_ITEMS_CONTRACT_OK items=2 units=3 action_rejections=#{wrong_contacts.size} cold_fixture_reads=2 mounted_events=0 native=false"
