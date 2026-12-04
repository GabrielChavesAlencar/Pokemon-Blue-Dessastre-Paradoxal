# Focused source contract. No engine, native battle, map mount or physical saves.
ROOT = File.expand_path("..", __dir__)
# The upstream Ambrette prerequisite is injected; the fossil and coast handlers are real.
module BlueKalosAmbrette
  def self.flags; $state; end
end
module GameData
  class Item
    def self.try_get(id); id unless id == $missing; end
    def self.get(id); Struct.new(:name).new(id.to_s); end
  end
end
require_relative "../scripts/regions/KalosGlittering"
require_relative "../scripts/regions/KalosCyllage"
Event=Struct.new(:id,:name,:map_id,:x,:y)
Actor=Struct.new(:facing) do
  def pbFacingEvent(_); facing; end
end
Bag=Struct.new(:items) do
  def quantity(id); items.fetch(id,0); end
end
def _INTL(text,*); text; end
def pbMessage(text, choices=nil,*)
  hook, $choose_hook = $choose_hook, nil
  hook.call if choices && hook
  choices ? $choice : nil
end
def pbConfirmMessage(*)
  hook, $confirm_hook = $confirm_hook, nil
  hook.call if hook
  $confirm
end
def pbReceiveItem(id)
  $received << id
  return false unless $accept
  $bag.items[id]=$bag.quantity(id)+1
  hook, $reward_hook = $reward_hook, nil
  hook.call if hook
  true
end
def check(ok, message); raise message unless ok; end
def setup(choice)
  id, name, x, y = BlueKalosGlittering::FOSSIL_SCIENTIST
  # Synthetic map number is not a reservation.
  event = Event.new(id,name,5901,x,y)
  $game_map = Struct.new(:map_id,:events).new(5901,{id=>event})
  $game_player=Actor.new(event)
  $bag=Bag.new({})
  $state={}
  $received=[]
  $choice=choice; $accept=true; $confirm=true; $missing=nil
  $choose_hook=nil; $confirm_hook=nil; $reward_hook=nil
  event
end
cave = BlueKalosGlittering
coast = BlueKalosCyllage
producer = File.read(File.join(ROOT,"scripts/regions/kalos_glittering.py"))
id,name,x,y=cave::FOSSIL_SCIENTIST
binding = "(#{id}, (#{x}, #{y}), \"#{name}\", \"scientist\")"
check(producer.scan(binding).length==1,"physical authored scientist event diverged")
[:JAWFOSSIL,:SAILFOSSIL].each_with_index do |species, choice|
  event=setup(choice)
  cave::FOSSIL_WINS.each do |key|
    check(!cave.scientist && !coast.coast_open? && $received.empty?,
          "missing #{key} did not keep the coast closed")
    $state[key]=true
  end
  event.name="SIMILAR_SCIENTIST"
  check(!cave.scientist && $received.empty?, "wrong event name used")
  event.name=name
  event.x+=1
  check(!cave.scientist && $received.empty?, "wrong event position used")
  event.x=x
  $game_player.facing=event.dup
  check(!cave.scientist && $received.empty?, "equivalent event not exact faced object")
  $game_player.facing=event
  $missing=:SAILFOSSIL
  check(!cave.scientist && $received.empty?, "missing item catalogue still offered")
  $missing=nil
  old=$choice; $choice=2
  check(!cave.scientist && $received.empty?,"defer awarded fossil")
  $choice=old; $confirm=false
  check(!cave.scientist && $received.empty?,"decline awarded fossil")
  $confirm=true
  $choose_hook=-> { $game_player.facing=nil }
  check(!cave.scientist && $received.empty?,"stale choice awarded fossil")
  $game_player.facing=event
  $confirm_hook=-> { $state[cave::FOSSIL_WINS.last]=false }
  check(!cave.scientist && !coast.coast_open? && $received.empty?,"pair prerequisite lost during dialogue")
  $state[cave::FOSSIL_WINS.last]=true
  bag=$bag
  $confirm_hook=-> { $bag=Bag.new({}) }
  check(!cave.scientist && $received.empty?, "new bag received fossil after stale confirmation")
  $bag=bag
  $accept=false
  check(!cave.scientist && !coast.coast_open? && !$state.key?("glittering_fossil"),"full bag set receipt")
  $accept=true
  $reward_hook=-> { check(!cave.scientist, "fossil reward reentered") }
  check(cave.scientist && coast.coast_open? && !cave.scientist &&
        bag.items=={species=>1} && $received==[species,species] &&
        $state["glittering_fossil"]==species.to_s,"missing/duplicate fossil or coast receipt")
end
puts "KALOS_K05_SOURCE_FOSSIL_OK authored_event=803:18,5 choices=2 full_bag=retry stale_post_bag_pair=denied receipt=once coast=guarded"
