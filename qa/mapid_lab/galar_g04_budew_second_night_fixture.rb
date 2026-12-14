require "json"
require "digest"
require_relative "../../scripts/regions/GalarMine2Story"
module BlueGalarBudewFirstNight
  def self.active;self;end
  def self.interact(k,i);[:first,k,i];end
end
def check(x,msg);raise msg unless x;end
root=ARGV.fetch(0)
r=JSON.parse(File.binread(File.join(root,"receipt.json")))
raw=File.binread(File.join(root,"GalarBudewSecondNight.rb"))
check(Digest::SHA256.hexdigest(raw)==r["script"]&&r["native"]==false&&!r["mounted"],"unsealed Budew source")
eval(raw,TOPLEVEL_BINDING,"GalarBudewSecondNight.rb",1)
g=BlueGalarBudewSecondNight
story=Struct.new(:next_event,:last) do
  def kabu_mission_open?;next_event==:done;end
  def observe(k,receipt)
    return false unless k==next_event
    self.last=receipt
    self.next_event={marnie: :second_rest,second_rest: :morning,morning: :done}.fetch(k)
    true
  end
end
class Mon
  attr_accessor :hp
  def initialize;@hp=1;end
  def totalhp;50;end
  def heal;@hp=totalhp;end
end
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:id,:map_id,:x,:y,:trigger,:name,:list)
Interpreter=Struct.new(:e) do
  def get_self;e;end
  def running?;true;end
end
$PokemonGlobal=Object.new
$player=Struct.new(:id,:party).new(88,[Mon.new])
def $player.heal_party;party.each(&:heal);end
$game_map=Map.new(7102,{})
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new
who=[$PokemonGlobal,$player,88,456].freeze
native=true;rested=false;secure=true;can_reward=false
count=0
s=story.new(:marnie)
args={revision:r["revision"],pin:r["candidate"],story:s,owner:->{who},first_rested:->(_){rested},
  verify:->(m,id,p){secure&&m.equal?($game_map)&&m.map_id==id&&p==r["candidate"]},catalog:->(*_){false},
  reward:->(_,_,items){count+=1;can_reward&&items=={card: :kabu,items:{BURNHEAL:2}}},
  enabled:->{native}}
def pbConfirmMessage(_);true;end
page=->(key){
  row=r["seats"].fetch(key.to_s)
  e=Actor.new(row["event"],7102,*row["cap"],0,"GALAR_BUDEW_"+key.to_s.upcase,[])
  i=Interpreter.new(e);i.instance_variable_set(:@list,e.list)
  $game_system.map_interpreter=i;$game_map.events[e.id]=e
  $game_player.x,$game_player.y,$game_player.direction=[*row["stand"],row["facing"]]
  i
}
check(!g.prepare(**args.merge(pin:"0"*64)),"incorrect old map accepted")
b=g.prepare(**args)
check(b&&g.publish!(b),"second visit did not bind")
check(g.interact(:marnie,page.call(:marnie))[0]==:first,"first-night fallback no longer works")
rested=true
check(!g.interact(:desk,page.call(:desk))&&$player.party.first.hp==1,"healed before Marnie")
# An independently witnessed stock win is upstream; this fixture isolates the two room actions.
s.next_event=:second_rest
secure=false
check(!g.interact(:desk,page.call(:desk))&&$player.party.first.hp==1,"unsigned fixture seat healed")
secure=true
check(g.interact(:desk,page.call(:desk))&&$player.party.first.hp==50&&s.next_event==:morning&&
  s.last.values_at(:kind,:visit,:first_ceremony_stay)==[:native_sleep,:after_mine2,false],"second rest mislabeled")
check(!g.interact(:marnie,page.call(:marnie))&&s.next_event==:morning,"bag refusal advanced contact")
can_reward=true
check(g.interact(:marnie,page.call(:marnie))&&s.kabu_mission_open?&&count==2&&
  s.last.values_at(:kabu_card_registered,:burn_heals_offered)==[true,2],"signed morning reward lost")
check(!g.interact(:marnie,page.call(:marnie))&&count==2,"second morning reward duplicated")
puts "MAPID_GALAR_G04_BUDEW_SECOND_NIGHT_FIXTURE_OK first_visit_preserved=true heal=true reward_retry=true native=false"
