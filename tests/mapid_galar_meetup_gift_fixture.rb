require "json"
require "digest"
require_relative "../scripts/regions/GalarMeetupGift"
def ck(ok,why);raise why unless ok;end
module BlueGalarRailEngineEnvelope
  def self.sha256(b);Digest::SHA256.hexdigest(b);end
end
module BlueRegions
  def self.snapshot;{"current"=>"GALAR"};end
end
module GameData
  module Item
    def self.exists?(k);k==:POKEMONBOXLINK;end
  end
end
class DummyBag
  attr_writer :blocked
  attr_reader :adds
  def initialize(count=0)
    @blocked=false
    @n=count
    @adds=0
  end
  def quantity(k);raise unless k==:POKEMONBOXLINK;@n;end
  def add(k,count);raise unless k==:POKEMONBOXLINK&&count==1
    @adds+=1
    return false if @blocked
    @n+=count
    true
  end
end
def pbMessage(_);nil;end
r=JSON.parse(File.binread(File.join(ARGV.fetch(0),"receipt.json")))
ck(r["event"]==7330&&r["stock_item"]=="POKEMONBOXLINK"&&!r["mounted"]&&r["dry_crossing_steps"]>0,"wrong authored gift seat")
p=r["candidate"]; token=r["source"]; x,y=r["action"]
revision=Digest::SHA256.hexdigest("galar:meetup-sonia:v1\n"+
  [7038,7330,r["actor_name"],r["sprite"],x,y,*r["stand"],r["face"],p].join(","))
BlueGalarMeetupGift.send(:remove_const,:PINS)
BlueGalarMeetupGift.const_set(:PINS,{token=>revision}.freeze)
$snapshot=false
$player=Struct.new(:id).new(82)
$PokemonGlobal=Object.new
$bag=DummyBag.new
$game_player=Struct.new(:x,:y,:direction).new(*r["stand"],r["face"])
ev=Struct.new(:id,:map_id,:name,:character_name,:trigger,:list,:x,:y).new(7330,7038,r["actor_name"],r["sprite"],0,[],x,y)
i=Struct.new(:get_self,:running?).new(ev,true)
i.instance_variable_set(:@list,ev.list)
$game_system=Struct.new(:map_interpreter).new(i)
$game_map=Struct.new(:map_id,:events).new(7038,{7330=>ev})
$game_temp=Struct.new(:player_transferring,:in_battle).new(false,false)
arrive=false
opts={revision:token,contact:{action:r["action"],stand:r["stand"],face:r["face"],sha256:p},
  attest:->(m,id,pin){m.equal?($game_map)&&id==7038&&pin==p},
  starter:->(_){ {owner_id:$player.id,personal_id:110} },rail_arrived:->(_){arrive},isolated:-> {true}}
ck(!BlueGalarMeetupGift.bind!(**opts.merge(contact:opts[:contact].merge(sha256:"0"*64))),"unsigned sprite seat")
gift=BlueGalarMeetupGift.bind!(**opts)
ck(gift&&gift.talk!(i)==:closed,"gave item without train")
arrive=true
$bag.blocked=true
ck(gift.talk!(i)==:retry&&!gift.seen?($PokemonGlobal),"failed stock insert must retry")
$bag.blocked=false
ck(gift.talk!(i)==:new_link&&gift.seen?($PokemonGlobal)&&$bag.quantity(:POKEMONBOXLINK)==1&&
   gift.talk!(i)==:already_done&&$bag.adds==2,"wrong same-owner retry/single award")
me=$PokemonGlobal
$player.id=83
ck(!gift.seen?(me)&&gift.talk!(i)==:closed,"cross-owner receipt accepted")
$PokemonGlobal=Object.new
$bag=DummyBag.new(1)
ck(gift.talk!(i)==:kept_existing&&gift.seen?($PokemonGlobal)&&$bag.adds==0,"duplicated existing stock item")
puts "MAPID_GALAR_G02_MEETUP_SONIA_FIXTURE_OK owned_preserved=true retry=true train_required=true native=false"
