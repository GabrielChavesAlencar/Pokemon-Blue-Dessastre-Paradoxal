require_relative "../scripts/regions/GalarRoute6Story"
require_relative "../scripts/regions/GalarRoute6NativeBattle"
module EventHandlers
 @listeners={}
 def self.add(a,b,f);@listeners[[a,b]]=f;end
 def self.emit(a,*args);@listeners.select{|k,_|k[0]==a}.each_value{|q|q.call(*args)};end
end
P=Struct.new(:id)
PK=Struct.new(:species,:form,:level,:gender)
Trainer=Struct.new(:items,:party) do
 def to_trainer;self;end
end
module GameData
 module Trainer
   def self.try_get(t,n,v);$rows[[t,n,v]];end
 end
end
Temp=Struct.new(:in_battle,:waiting_trainer,:battle_rules) do
 def clear_battle_rules;battle_rules.clear;end
end
def setBattleRule(r);$game_temp.battle_rules<<r;end
module TrainerBattle
 def self.start(_)
   EventHandlers.emit(:on_start_battle)
   EventHandlers.emit(:on_end_battle,$result,false)
   EventHandlers.emit(:on_end_battle,$result,false) if $duplicate
   $result==1
 end
end
def ck(x);raise "Route6 battle witness accepted an invalid result" unless x;end
m=BlueGalarRoute6NativeBattle
team=BlueGalarRoute6Story::TEAMS[:yell_one]
$rows={[m::TYPE,m::NAME,0]=>Trainer.new([],team.map{|x|PK.new(*x)})}
$PokemonGlobal=Object.new
$player=P.new(5)
$game_map=Object.new
$game_temp=Temp.new(false,nil,[])
owner=-> {[$PokemonGlobal,$player,$player.id,77]}
i=Object.new
trust=true
f=m.prepare(owner:owner,contact:->(k,j){k==:yell_one&&j.equal?(i)},catalog:->{trust},
  verify_foe:->(_,foe,k,_o){foe.party.size==2&&k==:yell_one},armed:->{trust})
ck(f&&!f.dispatch(:yell_one,team,i)&&f.install!)
ck(!f.dispatch(:yell_one,team,Object.new))
$result=2
ck(!f.dispatch(:yell_one,team,i)&&$game_temp.battle_rules.empty?)
$result=1
$duplicate=true
ck(!f.dispatch(:yell_one,team,i)&&$game_temp.battle_rules.empty?)
$duplicate=false
r=f.dispatch(:yell_one,team,i)
ck(r&&f.witness(:yell_one,team,r,owner.call)&&!f.witness(:yell_one,team,r,owner.call))
ck($game_temp.battle_rules.empty?)
trust=false
ck(!f.dispatch(:yell_one,team,i))
puts "MAPID_GALAR_G04_ROUTE6_NATIVE_BATTLE_DRIVER_SOURCE_OK witnessed_win_only=true mounted=false native=false"
