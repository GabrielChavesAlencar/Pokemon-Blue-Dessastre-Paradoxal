require "ostruct"
module PaldeaKitakamiFinalSign
  module A
    STORE=:@story
    def self.current_state(global); global.instance_variable_get(STORE) || {}; end
  end
  module D
    module F
      def self.owner?(map,event,id,label); event.id==id && event.name==label; end
    end
    module G
      def self.base_ending?(global); global.finished_base; end
    end
  end
  module F
    def self.place?(key,map,event,id,hero)
      key==:family && map.map_id==8063 && hero.x==4 && event.name=="Grandpa" && event.id==id
    end
  end
  def self.phase(global); global.fieldwork; end
  def self.ready?(global,bag); global.handed_mask && bag; end
end
BLUE_PALDEA_KITAKAMI_CRYSTAL={carmine:[8080,[15,6],"Fight"],collect:[8080,[14,7],"Crystal"]}.freeze
require_relative "paldea_kitakami_crystal"
Q=PaldeaKitakamiCrystal
$count=0
def check(v,msg); abort msg unless v; $count+=1; end
class Bag
  def initialize; @ids=[]; end
  def has?(id); @ids.include?(id); end
  def add(id); @ids<<id; true; end
  def remove(id); !!@ids.delete(id); end
end
bag=Bag.new
g=OpenStruct.new(fieldwork: :photo,handed_mask:true,finished_base:false)
def current(global,bag,mid,label,x,y)
  { global:global,bag:bag,map:OpenStruct.new(map_id:mid),event:OpenStruct.new(id:9,name:label),id:9,
    hero:OpenStruct.new(x:x,y:y),still_here:-> {true} }
end
family=current(g,bag,8063,"Grandpa",4,8)
fight=current(g,bag,8080,"Fight",15,6)
collect=current(g,bag,8080,"Crystal",14,7)
yes=-> (_) {true}
reg=-> {true}
check(Q.interact(:family,**family,present:yes,register:reg)==:locked,"Skipped rest")
g.fieldwork=:rest
check(Q.interact(:family,**family,present:yes,register:reg)==:summit,"Summit not opened")
check(Q.interact(:collect,**collect,present:yes,register:reg)==:locked,"Early reward")
p=OpenStruct.new(party:[OpenStruct.new(able?:true)])
check(Q.challenge(**fight,player:p,battle:-> (_profile,_foe) {4})==:unfinished,"Capture accepted")
check(Q.challenge(**fight,player:p,battle:-> (profile,foe) {
  check(profile==:before && foe==[30,[:TWISTER,:WATERPULSE,:DISARMINGVOICE,:RAINDANCE]],"Early Milotic data")
  2
})==:lost && Q.phase(g)==:summit,"Defeat advanced")
g.finished_base=true
check(Q.challenge(**fight,player:p,battle:-> (profile,foe) {
  check(profile==:after && foe==[73,[:DRAGONPULSE,:SURF,:ICEBEAM,:RAINDANCE]],"Late Milotic data")
  1
})==:milotic,"Victory not recorded")
check(Q.interact(:collect,**collect,present:yes,register:-> {false})==:no_space,"Award failure advanced")
check(Q.interact(:collect,**collect,present:yes,register:reg)==:cluster && bag.has?(Q::CLUSTER),"Physical crystal award")
check(Q.interact(:collect,**collect,present:yes,register:reg)==:locked,"Duplicate crystal")
check(Q.interact(:family,**family,present:yes,register:reg)==:theft && !bag.has?(Q::CLUSTER),"Physical crystal hand-in")
module GameData
  module Item
    def self.try_get(id); OpenStruct.new(is_poke_ball?:id==:POKEBALL); end
  end
end
class CatchFixture
  prepend PaldeaKitakamiCrystal::ProtectCrystalMilotic
  attr_reader :charged
  def initialize(party); @party2=party; @charged=0; end
  def pbRegisterItem(idx,item,*_); @charged+=1; true; end
  def pbDisplay(line); end
end
foe=Object.new
guard=CatchFixture.new([foe])
normal=CatchFixture.new([Object.new])
Q.instance_variable_set(:@locked_milotic,foe)
check(!guard.pbRegisterItem(0,:POKEBALL) && guard.charged==0,"Special capture consumed a ball")
check(guard.pbRegisterItem(0,:POTION) && guard.charged==1,"Medicine blocked")
check(normal.pbRegisterItem(0,:POKEBALL) && normal.charged==1,"Global capture regression")
Q.instance_variable_set(:@locked_milotic,nil)
check(guard.pbRegisterItem(0,:POKEBALL),"Capture lock lingered")
puts "KITAKAMI_CRYSTAL_FIXTURE_OK (#{$count} assertions)"
