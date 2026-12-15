require "ostruct"
module PaldeaBlueberryCampus
  STATE=:campus
  module A
    STORE=:@story
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(m,e,id,label); m.events[id].equal?(e) && e.id==id && e.name==label; end
  end
  def self.open?(g,b); g.open && b==:card; end
  def self.state(g); A.current_state(g).fetch(STATE); end
end

BLUE_PALDEA_BB_LACEY_TRIAL={
  reception:[8083,[14,22],"trial"],lacey:[8083,[11,21],"Lacey"]
}.freeze
require_relative "paldea_blueberry_lacey_trial"
P=PaldeaBlueberryLaceyTrial
C=P::C
g=OpenStruct.new(open:true)
def set(g,step,bp)
  g.instance_variable_set(:@story,{C::STATE=>{step:step,bp:bp}.freeze,other_region:17}.freeze)
end
def scene(g,x,y,n,id)
  e=OpenStruct.new(id:id,name:n)
  {global:g,bag: :card,map:OpenStruct.new(map_id:8083,events:{id=>e}),event:e,
   id:id,hero:OpenStruct.new(x:x,y:y),still_here:-> {true}}
end
def check(v,s); abort s unless v; $count+=1; end
$count=0
set(g,:donated,80)
r=scene(g,14,22,"trial",1)
l=scene(g,11,21,"Lacey",2)
check(P.enrol(l,confirm:-> {true})==:wrong_owner,"reception identity")
check(P.enrol(r,confirm:-> {true})==:locked,"campus membership")
set(g,:member,49)
check(P.enrol(r,confirm:-> {true})==:insufficient && C.state(g)[:bp]==49,"insufficient BP")
set(g,:member,80)
check(P.answer(l,given:-> (_) {abort "unpaid prompt"})==:locked,"paid gate")
check(P.enrol(r,confirm:-> {false})==:declined && C.state(g)[:bp]==80,"decline")
check(P.enrol(r,confirm:-> {r[:hero].x=10;true})==:stale && C.state(g)[:bp]==80,"teleport during confirmation")
r[:hero].x=14
check(P.enrol(r,confirm:-> {true})==:paid && C.state(g)[:bp]==30,"charge exactly 50")
check(P.enrol(r,confirm:-> {abort "charge twice"})==:already_paid,"double charge")
check(P.answer(l.merge(id:91),given:-> (_) {:cheeks})==:wrong_owner,"wrong event")
check(P.answer(l.merge(event:l[:event].dup),given:-> (_) {:cheeks})==:wrong_owner,"forged event")
check(P.answer(l,given:-> (_) {nil})==:paused,"cancel")
check(P.answer(l,given:-> (_) {:eyes})==:incorrect && P.state(g)[:question]==0,"wrong answer")
check(P.answer(l,given:-> (_) {l[:hero].y=23;:cheeks})==:stale,"moved when answering")
l[:hero].y=21
choices=[:cheeks,:eyes,:signed_cup,:pink_minior,:belly]
choices.each_with_index do |answer,i|
  check(!P.cleared?(g,:card),"cleared prematurely")
  check(P.answer(l,given:-> (q) {check(q==i,"quiz order");answer})==(i==4 ? :cleared : :next),"correct answer")
end
check(P.cleared?(g,:card) && !P.cleared?(g,:wrong_card),"receipt only for current challenger")
check(P.answer(l,given:-> (_) {abort "already finished"})==:already_cleared,"quiz done")
log=C::A.current_state(g)
check(log[:other_region]==17 && log.keys.sort_by(&:to_s)==[C::STATE,:other_region,P::KEY].sort_by(&:to_s),
      "quiz cannot set a battle/Championship/foreign flag")
puts "BLUEBERRY_LACEY_TRIAL_FIXTURE_OK (#{$count} assertions, map sealed)"
