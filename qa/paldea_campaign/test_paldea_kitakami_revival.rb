require "ostruct"
module PaldeaKitakamiCrystal
  module A
    STORE=:@state
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module D
    module S; end
    module G
      def self.base_ending?(g); g.finished; end
    end
    module F
      def self.owner?(map,event,id,name); event.id==id && event.name==name; end
    end
  end
  def self.ready?(g,b); !!b; end
  def self.phase(g); g.crystal; end
  def self.commit_for(key,g,before,val)
    return false unless A.current_state(g)==before
    g.instance_variable_set(A::STORE,before.merge(key=>val).freeze)
    true
  end
end
BLUE_PALDEA_KITAKAMI_REVIVAL={kieran:[8075,[9,10],"Kieran"],memorial:[8075,[10,9],"Monument"],hall:[8073,[14,12],"Caretaker"]}.freeze
require_relative "paldea_kitakami_revival"
R=PaldeaKitakamiRevival
$n=0
def check(v,msg); abort msg unless v; $n+=1; end
class Bag
  def initialize; @items=[]; end
  def has?(id); @items.include?(id); end
  def add(id); @items<<id; true; end
end
b=Bag.new
g=OpenStruct.new(crystal: :cluster,finished:true)
def ctx(g,b,key)
  mid,(x,y),label=BLUE_PALDEA_KITAKAMI_REVIVAL[key]
  {global:g,bag:b,map:OpenStruct.new(map_id:mid),event:OpenStruct.new(id:10,name:label),id:10,
   hero:OpenStruct.new(x:x,y:y),still_here:-> {true}}
end
k=ctx(g,b,:kieran)
m=ctx(g,b,:memorial)
h=ctx(g,b,:hall)
p=OpenStruct.new(money:62,party:[OpenStruct.new(able?:true)])
yes=-> (_) {true}
reg=-> {true}
check(R.challenge(**k,player:p,battle:-> (*) {abort "Duel without theft"})==:locked,"Theft prerequisite not enforced")
g.crystal=:theft
check(R.challenge(**k,player:p,battle:-> (_profile,_team) {2})==:lost && p.money==62,"Losing advanced")
check(R.progress(:memorial,**m,present:yes,register:reg)==:locked,"Awakening skipped mask")
check(R.challenge(**k,player:p,battle:-> (profile,team) {
  check(profile==:after && team.map{|z|z[0,2]}==[[:YANMEGA,68],[:GLIGAR,66],[:CRAMORANT,65],[:DIPPLIN,69],[:POLIWRATH,71]],"After ending roster")
  1
})==:duel && p.money==3186,"Victory or payout")
check(R.progress(:kieran,**k,present:yes,register:-> {false})==:no_space,"Bag failure skipped award")
check(R.progress(:kieran,**k,present:yes,register:reg)==:mask && b.has?(R::RETURNED),"Mask not returned")
check(R.progress(:kieran,**k,present:yes,register:reg)==:locked,"Duplicate mask")
check(R.progress(:memorial,**m.merge(id:99),present:yes,register:reg)==:wrong_owner,"Remote memorial")
check(R.progress(:hall,**h,present:yes,register:reg)==:locked,"Hall too early")
check(R.progress(:memorial,**m,present:yes,register:reg)==:revived,"No physical awakening")
check(R.progress(:hall,**h,present:yes,register:reg)==:hall,"Caretaker did not advance")
puts "KITAKAMI_REVIVAL_FIXTURE_OK (#{$n} assertions)"
