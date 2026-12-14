require "json"
require "digest"
require_relative "../../scripts/regions/GalarMine2Story"
require_relative "../../scripts/regions/GalarMine2Host"
module BlueGalarRailEngineEnvelope
  def self.sha256(x);Digest::SHA256.hexdigest(x);end
end
module BlueGalarMine2HopAlly
  def self.bind(**);->{true};end
end
class TaggedDriver
  def initialize(tag);@tag=tag;end
  def run(r)
    return nil if r[:scene]!=@tag
    @issued=if @tag==:bede
      {request:r,map:7027,owner:r[:owner],starter:r[:starter],kind: :real_trainer_win,
        opponent: :mine2_bede,roster:BlueGalarMine2Story::BEDE,result:1,real_battle:true}.freeze
    else
      party=BlueGalarMine2Story.hop_party(:GROOKEY)
      {request:r,map:7027,owner:r[:owner],starter:r[:starter],kind: :real_double_win,ally: :hop,
        opponents:[:mine2_yell_a,:mine2_yell_b],foes:BlueGalarMine2Story::YELL,result:1,battle_size:[2,2],
        ally_slots_distinct:true,ally_party_owner:173,player_initial_species: :GROOKEY,
        ally_party:party,ally_species:party.map(&:first)}.freeze
    end
  end
  def attest(r,receipt,who)
    return false unless receipt&&receipt.equal?(@issued)&&receipt[:request].equal?(r)&&who[2]==r[:owner]
    @issued=nil
    true
  end
end
module BlueGalarMine2BedeOpponent
  RECORD=[:fixture_bede,"Bede",0].freeze
  def self.bind(**);TaggedDriver.new(:bede);end
end
module BlueGalarMine2YellOpponent
  FOES=[[:fixture_yell_a,"A",0],[:fixture_yell_b,"B",0]].freeze
  def self.bind(**);TaggedDriver.new(:yell);end
end
module BlueGalarMine2Travel
  def self.prepare(**h);h;end
  def self.publish!(h);@h=h;true;end
  def self.h;@h;end
end
module BlueGalarNativeActionTransit
  def self.installed?;false;end
  def self.install!;true;end
end
module BlueGalarMine2SceneBridge
  def self.prepare(**h);h;end
  def self.publish!(h);@h=h;true;end
  def self.h;@h;end
end
module GameData
  module Trainer
    def self.try_get(*k);k;end
  end
end
def check(v,m);raise m unless v;end

dir=ARGV.fetch(0)
receipt=JSON.parse(File.binread(File.join(dir,"receipt.json")))
payload=File.binread(File.join(dir,"host-packet.json"))
data=JSON.parse(payload)
map=Struct.new(:map_id)
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(71)
$game_map=map.new(7027)
who=[$PokemonGlobal,$player,71,613].freeze
enabled=true;post=false;signed=true;kabu_ok=false;shift=false
args={packet:payload,pin:receipt["payload"],decode:->(s){JSON.parse(s)},enabled:->{enabled},owner:->{who},
 initial_species:->(_){:GROOKEY},water_badge:->(_){true},post_hop:->(_){post},
 attest_live:->(m,id,p){m.equal?($game_map)&&p==data["maps"][id.to_s]},attest_trainer:->(id,r){signed&&id==r},
 mine_action:->(*_){true},kabu_scene:->(*_){$game_map=map.new(7028) if shift;kabu_ok}}
check(!BlueGalarMine2Host.prepare(**args.merge(pin:"0"*64)),"unverified packet accepted")
enabled=false
check(!BlueGalarMine2Host.prepare(**args),"active outside isolated host")
enabled=true
b=BlueGalarMine2Host.prepare(**args)
check(b&&b.mount!&&!b.mount!,"host mount repeated or rejected")
scene=BlueGalarMine2SceneBridge.h;travel=BlueGalarMine2Travel.h
story=scene[:story]
check(story.next_event==:entered&&!travel[:post_hop].call(who),"unearned departure")
post=true
check(travel[:post_hop].call(who),"same-owner post-HOP rejected")
src=map.new(7004)
cue={scope: :mine2_outskirts,cohort:data["travel_cohort"],owner:who,source:src,
  role:7027,native_map:$game_map}.freeze
open={map:7027,owner:71,starter:613,kind: :native_arrival,from:7004,via: :hulbury_to_mine,
  arrival_checked:true,native_cue:cue}
check(!story.observe(:entered,open.merge(native_cue:cue.merge(role:7028).freeze))&&story.observe(:entered,open),
  "mismatched arrival accepted or native ticket rejected")
rq=->(tag){{scene:tag,map:7027,owner:71,starter:613,interpreter:Object.new}.freeze}
be=rq.call(:bede)
signed=false
check(!scene[:drive].call(be),"unverifiable catalog granted encounter")
signed=true
res=scene[:drive].call(be)
check(res&&!story.observe(:bede,res)&&scene[:attest_result].call(be,res,who)&&
  story.observe(:bede,res)&&!story.observe(:bede,res),"untrusted/replayable Bede receipt")
ye=rq.call(:yell)
res=scene[:drive].call(ye)
check(res&&scene[:attest_result].call(ye,res,who)&&story.observe(:yell,res),"observed hop result not forwarded")
ka=rq.call(:kabu)
check(!scene[:drive].call(ka),"unfinished dialogue counted")
shift=true;kabu_ok=true
check(!scene[:drive].call(ka),"early map change counted as Kabu")
$game_map=map.new(7027);shift=false
ka_result=scene[:drive].call(ka)
check(ka_result&&scene[:attest_result].call(ka,ka_result,who)&&story.observe(:kabu,ka_result)&&
  story.next_event==:outskirts&&!b.mission_open?,"local completion did not preserve separate transfer")
enabled=false
check(!scene[:drive].call(rq.call(:bede)),"disabled host still runs story")
puts "MAPID_GALAR_G04_MINE2_HOST_FIXTURE_OK guarded_story=true kabu_before_transfer=true receipts_once=true native=false"
