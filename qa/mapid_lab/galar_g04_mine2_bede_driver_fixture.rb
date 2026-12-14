require_relative "../../scripts/regions/GalarMine2Story"
require_relative "../../scripts/regions/GalarMine2BedeOpponent"
module EventHandlers
  @hooks={}
  def self.add(stage,id,p);@hooks[[stage,id]]=p;end
  def self.remove(stage,id);@hooks.delete([stage,id]);end
  def self.fire(stage,*a);@hooks.each{|(key,_),p|p.call(*a) if key==stage};end
  def self.count;@hooks.size;end
end
module GameData
  module TrainerType
    def self.try_get(_);Struct.new(:base_money).new(120);end
  end
  module Trainer
    def self.try_get(*key);$catalog[key];end
  end
end
module TrainerBattle
  def self.start(foe)
    $battles<<foe
    EventHandlers.fire(:on_start_battle)
    EventHandlers.fire(:on_end_battle,$decision,true)
    $decision==1
  end
end
def setBattleRule(*args);$game_temp.battle_rules.replace(args);end
def pbConfirmMessage(_);$consent;end
def check(v,m);raise m unless v;end
Actor=Struct.new(:id,:map_id,:trigger,:name,:list)
Ip=Struct.new(:actor) do
  def get_self;actor;end
  def running?;true;end
end
Mon=Struct.new(:species,:form,:level) do
  def able?;true;end
end
Foe=Struct.new(:trainer_type,:items,:party) do
  def to_trainer;self;end
end
Temp=Struct.new(:in_battle,:player_transferring,:waiting_trainer,:battle_rules) do
  def clear_battle_rules;battle_rules.clear;end
end
map=Struct.new(:map_id,:events)
actor=Actor.new(7370,7027,0,"GALAR_MINE2_STORY_BEDE",[])
i=Ip.new(actor);i.instance_variable_set(:@list,actor.list)
$game_system=Struct.new(:map_interpreter).new(i)
$game_map=map.new(7027,{7370=>actor})
$game_temp=Temp.new(false,false,nil,[])
$PokemonGlobal=Struct.new(:partner).new
$player=Struct.new(:id,:party).new(7,[Mon.new(:WOOLOO,0,20)])
who=[$PokemonGlobal,$player,7,4].freeze
req={scene: :bede,map:7027,event:7370,owner:7,starter:4,interpreter:i}.freeze
r=BlueGalarMine2BedeOpponent
$catalog={r::RECORD=>Foe.new(r::TYPE,[],BlueGalarMine2Story::BEDE.map{|s,f,l|Mon.new(s,f==:galarian ? 1 : 0,l)})}
b=r.bind(owner:->{who},contact:->(m,j,o){m.equal?($game_map)&&j.equal?(i)&&o==who})
$battles=[];$consent=false;$decision=1
check(!b.run(req)&&$battles.empty?,"battle launched after decline")
$consent=true;$decision=2
check(!b.run(req)&&$battles.size==1&&$game_temp.battle_rules.empty?&&EventHandlers.count==0,"loss advanced story or leaked rules")
$decision=1
fake=b.run(req)
check(fake&&fake[:roster].size==4&&!b.attest(req,fake.dup,who),"wrong battle signer")
check(b.attest(req,fake,who)&&!b.attest(req,fake,who)&&EventHandlers.count==0,"valid win was replayable or leaked callbacks")
$catalog[r::RECORD].party.last.form=0
check(!b.run(req)&&$battles.size==2,"non-Galarian Ponyta accepted")
$PokemonGlobal=Struct.new(:partner).new
check(!b.run(req),"different save inherited battle")
puts "MAPID_GALAR_G04_MINE2_BEDE_DRIVER_FIXTURE_OK decline_safe=true loss_safe=true distinct_win=true native=false"
