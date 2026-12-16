requirement=->(label,x) { raise label unless x; puts "PASS #{label}" }
KofuMap=Struct.new(:map_id,:events)
KofuEvent=Struct.new(:name,:x,:y)
KofuHero=Struct.new(:x,:y,:direction)
KofuSave=Struct.new(:nextBattleBGM,:nextBattleVictoryBGM)
$PokemonGlobal=KofuSave.new
$game_player=KofuHero.new(33,42,6)
$game_map=KofuMap.new(8006,{})
gym=PaldeaCascarrafaKofu
quest=PaldeaKofuTest
save=$PokemonGlobal
worlds={}
MOUNTED.each do |mid,list|
  events={}
  list.each {|id,name,x,y|events[id]=KofuEvent.new(name,x,y)}
  worlds[mid]=KofuMap.new(mid,events)
end
$game_map=worlds[8006]
desk=$game_map.events.fetch(1)
clerk=$game_map.events.fetch(4)
ret=$game_map.events.fetch(3)
exit_gate=$game_map.events.fetch(5)
act=->(step,answer=1,options=[0,1]) {
  map=worlds[quest::MAPS.fetch(step)[0]]
  id={desk:1,guard:1,kofu:2,auction:3}.fetch(step)
  quest.do_step(global:save,map:map,id:id,event:map.events[id],step:step,battle:-> { answer },choose:->(*args){options.shift},reset:-> {})
}
requirement.call("briefing-required",act.call(:desk)==:briefing_required && !gym.lobby?(1,desk))
save.instance_variable_set(:@briefed,true)
requirement.call("owned-wallet",act.call(:desk)==:carrying_wallet && act.call(:desk)==:already_done)
requirement.call("Hugo-loss",act.call(:guard,2)==:lost_retry && !gym.lobby?(1,desk))
requirement.call("Hugo-win-once",act.call(:guard)==:guard_defeated && act.call(:guard)!=:guard_defeated)
requirement.call("wallet-return",act.call(:kofu)==:auction_ready)
requirement.call("auction-cancel",act.call(:auction,1,[nil])==:auction_deferred && !gym.lobby?(1,desk))
$game_player=KofuHero.new(87,10,8)
requirement.call("arena-before-win",!gym.court?(4,clerk))
requirement.call("auction-once",act.call(:auction)==:auction_won && act.call(:auction)==:already_done)
requirement.call("arena-after-win",gym.court?(4,clerk))
$game_player=KofuHero.new(33,42,6)
requirement.call("lobby-after-win",gym.lobby?(1,desk) && !gym.lobby?(1,desk.dup))
$game_player.direction=4
requirement.call("wrong-facing",!gym.lobby?(1,desk))
$game_player=KofuHero.new(86,20,2)
requirement.call("lobby-return",gym.leave_lobby?(3,ret))
$game_player=KofuHero.new(37,40,2)
requirement.call("arena-return",gym.leave_court?(5,exit_gate))
PaldeaKofuTransit::EDGES.each do |key,row|
  $game_map=worlds.fetch(row[0])
  id,e=$game_map.events.find{|_,ev|ev.name==row[2]}
  $game_player=KofuHero.new(*row[1],2)
  save.instance_variable_set(:@briefed,false)
  requirement.call("#{key}-locked",!PaldeaKofuTransit.guard?(id,e,key))
  save.instance_variable_set(:@briefed,true)
  requirement.call("#{key}-pass",PaldeaKofuTransit.guard?(id,e,key))
  $game_player.x+=1
  requirement.call("#{key}-stale",!PaldeaKofuTransit.guard?(id,e,key))
end
module RPG
 AudioFile=Struct.new(:name,:volume,:pitch)
end
module BlueMusic
 def self.entry(*);$pref;end
 def self.kanto_factory_pool?(*);false;end
 def self.valid_track?(name);true;end
end
[8006,8007].each do |id|
 $game_map=worlds[id]
 label=id==8006 ? "Gym Leader Battle" : "SV_039"
 name=id==8006 ? "Gym Leader Victory" : "SV_040"
 MapIDKofuScore.playing(id) do
  requirement.call("music-#{id}",MapIDKofuScore.cue(false).name.include?(label) && MapIDKofuScore.cue(true).name.include?(name))
  $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new("Evento")
  requirement.call("event-#{id}",MapIDKofuScore.cue(false).name=="Evento")
  $PokemonGlobal.nextBattleBGM=nil
  $pref=["","mute"]
  requirement.call("muted-#{id}",MapIDKofuScore.cue(false).nil?)
  $pref=nil
  $game_map=worlds[8034]
  requirement.call("map-change-#{id}",MapIDKofuScore.cue(false).nil?)
 end
 requirement.call("cleanup-#{id}",MapIDKofuScore.cue(false).nil?)
end
# Exercise the bag protocol with actual mounted event names and controlled battle answers.
class TrialBag
 attr_accessor :pockets
 def initialize; @pockets=[{}];end
 def quantity(k);@pockets[0].fetch(k,0);end
 def can_add?(*);true;end
 def add_all(k,n);@pockets[0][k]=quantity(k)+n;true;end
 def remove(k,n);return false if quantity(k)<n;@pockets[0][k]-=n;true;end
end
module PaldeaKofuMarket
 def self.item;true;end
 def self.hugo;$hugo;end
 def self.choose(*);$moves.shift;end
end
def pbMessage(*);end
$bag=TrialBag.new
$player=Struct.new(:money,:heal_party).new(100,0)
$PokemonGlobal=KofuSave.new
$PokemonGlobal.instance_variable_set(:@briefed,true)
market=PaldeaKofuMarket
play=-> (key){
 mid=quest::MAPS.fetch(key)[0]
 $game_map=worlds[mid]
 $game_player=KofuHero.new(*market::STANCES[key],8)
 id={desk:1,guard:1,kofu:2,auction:3}.fetch(key)
 market.run(id,$game_map.events[id],key)
}
2.times {play.call(:desk)}
requirement.call("one-wallet",$bag.quantity(market::WALLET)==1)
$hugo=2
requirement.call("retain-on-loss",play.call(:guard)==:lost_retry && $bag.quantity(market::WALLET)==1)
$hugo=1
requirement.call("return-once",play.call(:guard)==:guard_defeated && play.call(:kofu)==:auction_ready && $bag.quantity(market::WALLET)==0)
$moves=[nil]
requirement.call("no-debit",play.call(:auction)==:auction_deferred && $player.money==100)
$moves=[0,1]
win=play.call(:auction)
cash=$player.money
requirement.call("change-once",win==:auction_won && cash==50100-quest.state($PokemonGlobal)[:paid] && play.call(:auction)==:already_done && cash==$player.money)
puts 'KOFU_WINDOWS_STATIC_OK'
