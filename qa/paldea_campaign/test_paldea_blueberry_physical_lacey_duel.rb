require "ostruct"
module PaldeaBlueberryCampus
  module A
    STORE=:@story
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(m,e,id,label); m.events[id].equal?(e) && e.name==label; end
  end
  def self.open?(g,b); b==:card; end
  def self.state(g); {step: :member}; end
end
module PaldeaBlueberryLaceyTrial
  def self.valid_scene?(name,c)
    name==:lacey && c[:map].map_id==8083 && [c[:hero].x,c[:hero].y]==[11,20] && c[:still_here].call &&
      PaldeaBlueberryCampus::F.owner?(c[:map],c[:event],c[:id],"Paldea: Coastal Plaza Lacey [QA]")
  end
  def self.cleared?(g,b); g.quiz && b==:card; end
end
dir=ARGV.fetch(0)
require File.expand_path("paldea_blueberry_elite_roster.rb",dir)
require File.expand_path("paldea_blueberry_elite_league.rb",dir)
require_relative "paldea_blueberry_physical_lacey_duel"
BLUE_PALDEA_BB_LEAGUE={lacey:[8083,[11,20],"Paldea: Coastal Plaza Lacey [QA]"]}.freeze
E=PaldeaBlueberryEliteLeague
P=PaldeaBlueberryPhysicalLaceyDuel
g=OpenStruct.new(quiz:false)
g.instance_variable_set(:@story,{fee:{paid:true,remaining_bp:0}.freeze}.freeze)
e=OpenStruct.new(name:"Paldea: Coastal Plaza Lacey [QA]")
h=OpenStruct.new(x:11,y:20)
m=OpenStruct.new(map_id:8083,events:{8=>e})
ctx={map:m,event:e,id:8,hero:h,global:g,bag: :card,still_here:-> {true}}
mon=OpenStruct.new(able?:true)
player=OpenStruct.new(party:[mon,mon],money:31)
$n=0
def check(ok,msg); abort msg unless ok; $n+=1; end
media=-> {abort "called media before the trial"}
battle_blocked=-> {abort "called the duel while closed"}
check(P.dispatch(ctx,player:player,quiz:-> {:quiz},duel:battle_blocked,media_ready:media)==:quiz,"lost quiz before duel")
check(P.dispatch(ctx.merge(id:2),player:player,quiz:-> {:quiz},duel:battle_blocked,media_ready:media)==:wrong_owner,"forged event")
check(E.challenge(:lacey,ctx,player:player,battle:battle_blocked)==:locked,"adapter bypasses quiz")
g.quiz=true
quiz_blocked=-> {abort "restarted quiz"}
player.party.pop
check(P.dispatch(ctx,player:player,quiz:quiz_blocked,duel:battle_blocked,media_ready:media)==:need_two,"allowed fewer than two")
check(E.challenge(:lacey,ctx,player:player,battle:battle_blocked)==:need_two,"native adapter allowed fewer than two")
player.party<<mon
check(!P.media_armed? && P.dispatch(ctx,player:player,quiz:quiz_blocked,duel:battle_blocked,
                                    media_ready:P.method(:media_armed?))==:media_sealed,"missing media opened the duel")
check(g.instance_variable_get(:@story)=={fee:{paid:true,remaining_bp:0}} && player.money==31,"changed fee or money")
native_stub=-> { E.challenge(:lacey,ctx,player:player,battle:->(who,team) {
  check(who==:lacey && team.length==6 && team.last[0]==:EXCADRILL && team.last[5]==:FAIRY,"wrong original team")
  1
}) }
check(P.dispatch(ctx,player:player,quiz:quiz_blocked,duel:native_stub,media_ready:-> {true})==:won,"owned battle acceptance")
check(player.money==12831 && E.state(g)[:claimed].empty? && E.state(g)[:won]==[:lacey],"fee/reward/victory mixed")
player.party.clear
check(P.dispatch(ctx,player:player,quiz:quiz_blocked,duel:-> {
  check(E.challenge(:lacey,ctx,player:player,battle:battle_blocked)==:already_won,"restarted a won battle")
  :reward_claim
},media_ready:media)==:reward_claim,"prior reward cannot be claimed later")
check(player.money==12831 && g.instance_variable_get(:@story)[:fee]=={paid:true,remaining_bp:0},"duplicate cash or BP change")
puts "PALDEA_BB_LACEY_DUEL_BIND_FIXTURE_OK (#{$n} assertions, media sealed)"
