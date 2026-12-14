require_relative "../../scripts/regions/GalarFirstThreeGyms"
require_relative "../../scripts/regions/GalarKabuArenaBattle"
def ck(v,m);raise m unless v;end
module GameData
  module Trainer
    def self.try_get(*key);$record if key==BlueGalarFirstThreeGyms::TRAINERS[:kabu];end
  end
end
module EventHandlers
  @h={}
  def self.add(ev,id,cb);@h[[ev,id]]=cb;end
  def self.remove(ev,id);@h.delete([ev,id]);end
  def self.fire(ev,*a);@h.each{|(e,_),cb|cb.call(*a) if e==ev};end
  def self.size;@h.size;end
end
module TrainerBattle
  def self.start_core(foe)
    $bouts+=1
    EventHandlers.fire(:on_start_battle)
    EventHandlers.fire(:on_end_battle,$outcome,true)
    $outcome
  end
end
module BlueGalarMotostokeArenaGate
  def self.talk(key,_);[:ceremony,key];end
end
def setBattleRule(*r);$game_temp.rules.replace(r);end
def pbConfirmMessage(_);true;end
Mon=Struct.new(:species,:level,:form) do
  def able?;true;end
end
Foe=Struct.new(:party,:trainer_type,:items) do
  def to_trainer;self;end
end
Temp=Struct.new(:in_battle,:player_transferring,:waiting_trainer,:rules) do
  def battle_rules;rules;end
  def clear_battle_rules;rules.clear;end
end
Actor=Struct.new(:id,:map_id,:x,:y,:trigger,:name,:list)
Ip=Struct.new(:actor) do
  def get_self;actor;end
  def running?;true;end
end
actor=Actor.new(7342,7103,20,11,0,"GALAR_CEREMONY_ROSE",[])
i=Ip.new(actor);i.instance_variable_set(:@list,actor.list)
$game_map=Struct.new(:map_id,:events).new(7103,{7342=>actor})
$game_player=Struct.new(:x,:y,:direction).new(20,12,8)
$game_system=Struct.new(:map_interpreter).new(i)
$game_temp=Temp.new(false,false,nil,[])
$PokemonGlobal=Struct.new(:partner).new
$player=Struct.new(:id,:party).new(88,[Mon.new(:WOOLOO,20,0)])
$record=Foe.new(BlueGalarFirstThreeGyms::TEAMS[:kabu].map{|r|Mon.new(*r)},:BLUE_GALAR_KABU,[])
owner=[$PokemonGlobal,$player,88,456].freeze
phase=:ceremony;gmax=false;can_badge=false
$outcome=2;$bouts=0;grants=0
ledger=Struct.new(:mission,:won,:badge,:cb) do
  def mission?(_);mission;end
  def won?(_);won;end
  def badge?(_);badge;end
  def observe(kind,gym,p)
    return false unless cb.call(kind,gym,p)
    case kind
    when :battle then self.won=true;true
    when :badge then self.badge=true;true
    else false
    end
  end
end.new(true,false,false,nil)
profile=->(kind,data,*_){
  case kind
  when :prepare then gmax ? {role: :kabu,mode: :gigantamax,ready:true,ace:data.party.last}.freeze : nil
  when :confirm,:close then true
  end
}
b=BlueGalarKabuArenaBattle.bind(owner:->{owner},arena:->(*_){true},catalog:->(*_){true},
 mission:->(*_){true},profile:profile,phase:->(_){phase},ledger:ledger,
 badge_award:->(*_){grants+=1;can_badge},route_reward:->(*_){:tm_claim})
ledger.cb=->(k,g,p){b.attests?(k,g,p,owner)}
ck(b&&BlueGalarKabuArenaBattle.publish!(b)&&BlueGalarKabuArenaBattle.interact(i)==[:ceremony,:rose],"ceremony fallback changed")
phase=:fire_challenge
ck(b.challenge!(i)==:closed,"ceremony access bypassed challenge")
cue={role:7103,owner:owner,native_map:$game_map,ticket:{key: :mission_to_arena}.freeze}.freeze
ck(b.admit!(cue)&&b.challenge!(i)==:closed&&$bouts==0,"no Gmax support but ordinary boss opened")
gmax=true
ck(b.challenge!(i)==:retry&&!ledger.won&&grants==0&&EventHandlers.size==0,"loss awarded badge")
$outcome=1
ck(b.challenge!(i)==:retry&&ledger.won&&!ledger.badge&&grants==1&&$bouts==2,"win/award not separated")
can_badge=true
ck(b.challenge!(i)==:tm_claim&&ledger.badge&&$bouts==2&&grants==2,"badge retry required another battle")
ck(b.challenge!(i)==:tm_claim&&grants==2&&$game_temp.rules.empty?,"badge reissued")
puts "MAPID_GALAR_G04_KABU_ARENA_BATTLE_FIXTURE_OK mission_required=true gmax_required=true badge_retry=true native=false"
