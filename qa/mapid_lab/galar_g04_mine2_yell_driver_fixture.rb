require_relative "../../scripts/regions/GalarMine2Story"
require_relative "../../scripts/regions/GalarMine2YellOpponent"
module EventHandlers
  @hooks={}
  def self.add(stage,id,p);@hooks[[stage,id]]=p;end
  def self.remove(stage,id);@hooks.delete([stage,id]);end
  def self.fire(stage,*a);@hooks.each{|(key,_),p|p.call(*a) if key==stage};end
  def self.size;@hooks.size;end
end
module GameData
  module Trainer
    def self.try_get(*key);$foes[key];end
  end
end
module BattleCreationHelperMethods
  def self.prepare_battle(view);view;end
end
View=Struct.new(:player,:opponent,:sideSizes,:party1starts,:party2starts)
class TrainerBattle
  def self.start_core(*foes)
    p=$PokemonGlobal.partner
    partner=NPCTrainer.new(p[0],p[1],p[2],p[3],[])
    view=View.new([$player,partner],foes,$shape,[0,$player.party.size],[0,foes[0].party.size])
    BattleCreationHelperMethods.prepare_battle(view)
    EventHandlers.fire(:on_end_battle,$decision,true)
    $decision
  end
end
def setBattleRule(*args);$game_temp.battle_rules.replace(args);end
def check(v,m);raise m unless v;end
Actor=Struct.new(:id,:map_id,:trigger,:name,:list)
Ip=Struct.new(:actor) do
  def get_self;actor;end
  def running?;true;end
end
Mon=Struct.new(:species,:form,:level) do
  def able?;true;end
end
NPCTrainer=Struct.new(:trainer_type,:name,:id,:party,:items) do
  def to_trainer;self;end
end
Temp=Struct.new(:in_battle,:player_transferring,:waiting_trainer,:battle_rules) do
  def clear_battle_rules;battle_rules.clear;end
end
e=Actor.new(7373,7027,0,"GALAR_MINE2_STORY_YELL",[])
i=Ip.new(e);i.instance_variable_set(:@list,e.list)
$game_system=Struct.new(:map_interpreter).new(i)
$game_map=Struct.new(:map_id,:events).new(7027,{7373=>e})
$game_temp=Temp.new(false,false,nil,[])
$PokemonGlobal=Struct.new(:partner).new
$player=Struct.new(:id,:party).new(7,[Mon.new(:GROOKEY,0,20)])
owner=[$PokemonGlobal,$player,7,612].freeze
request={scene: :yell,map:7027,event:7373,owner:7,starter:612,interpreter:i}.freeze
g=BlueGalarMine2YellOpponent
check([:GROOKEY,:SCORBUNNY,:SOBBLE].map{|x|g.hop_party(x).last}==
  [[:DRIZZILE,24],[:THWACKEY,24],[:RABOOT,24]],"wrong original starter variants")
$foes=g::FOES.zip(BlueGalarMine2Story::YELL).to_h{|(id,name,v),team|
  [[id,name,v],NPCTrainer.new(id,name,58,team.map{|s,f,l|Mon.new(s,f==:galarian ? 1 : 0,l)},[])]}
reuse_player=false
b=g.bind(contact:->(m,j,o){m.equal?($game_map)&&j.equal?(i)&&o==owner},owner:->{owner},
  initial_species:->(_){:GROOKEY},hop:->(_,mons){
    NPCTrainer.new(:BLUE_GALAR_HOP,"Hop",39,reuse_player ? $player.party : mons.map{|s,l|Mon.new(s,0,l)},[])
  })
check(b,"could not bind")
$shape=[1,1];$decision=1
check(!b.run(request)&&$PokemonGlobal.partner.nil?,"wrong shape received credit or left partner")
$shape=[2,2];$decision=2
check(!b.run(request)&&$game_temp.battle_rules.empty?&&EventHandlers.size==0,"loss advanced story or leaked state")
$decision=1
$PokemonGlobal.partner=:prior
check(!b.run(request)&&$PokemonGlobal.partner==:prior,"pre-existing partner changed")
$PokemonGlobal.partner=nil
reuse_player=true
check(!b.run(request),"player party installed as Hop")
reuse_player=false
receipt=b.run(request)
check(receipt&&receipt[:ally_species]==[:WOOLOO,:CORVISQUIRE,:DRIZZILE]&&receipt[:ally_party_owner]==39&&
  receipt[:battle_size]==[2,2]&&receipt[:player_initial_species]==:GROOKEY&&
  receipt[:ally_party]==[[:WOOLOO,22],[:CORVISQUIRE,21],[:DRIZZILE,24]]&&!b.attest(request,receipt.dup,owner)&&
  b.attest(request,receipt,owner)&&!b.attest(request,receipt,owner)&&$PokemonGlobal.partner.nil?,
  "ambiguous or replayed stock result")
$PokemonGlobal=Struct.new(:partner).new
check(!b.run(request),"another owner inherited contact")
puts "MAPID_GALAR_G04_MINE2_YELL_DRIVER_FIXTURE_OK hop_variants=3 distinct_slots=true outcome_once=true native=false"
