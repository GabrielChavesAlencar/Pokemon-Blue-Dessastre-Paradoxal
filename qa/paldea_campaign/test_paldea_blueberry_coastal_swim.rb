require "ostruct"
module PaldeaBlueberryCampus
  module F
    def self.owner?(map,event,id,label); map.events[id].equal?(event) && event.name==label; end
  end
  def self.open?(global,bag); global.open && bag==:card; end
  def self.state(global); {step:global.step}; end
end
BLUE_PALDEA_COASTAL_SWIM={
  shore:[[21,38],[21,39],"Shore"], island:[[10,15],[10,16],"Island"]
}.freeze
require_relative "paldea_blueberry_coastal_swim"
P=PaldeaBlueberryCoastalSwim
global=OpenStruct.new(open:true,step: :member)
flags={global:global,bag: :card,swim_earned:true,facing:[21,38],free:true}
hero=OpenStruct.new(x:21,y:39)
event=OpenStruct.new(name:"Shore")
m=OpenStruct.new(map_id:8083,events:{1=>event})
$n=0
def check(ok,msg); abort msg unless ok; $n+=1; end
check(P.permitted?(:shore,m,event,1,hero,**flags),"signed shore")
check(!P.permitted?(:shore,m,event,1,hero,**flags.merge(swim_earned:false)),"absent actual Titan receipt")
check(!P.permitted?(:shore,m,event,1,hero,**flags.merge(free:false)),"already surfing or wrong terrain")
check(!P.permitted?(:shore,m,event,1,hero,**flags.merge(facing:[22,38])),"direction guard")
check(!P.permitted?(:shore,m,event.dup,1,hero,**flags),"wrong event instance")
check(!P.permitted?(:shore,m,event,2,hero,**flags),"wrong event ID")
check(!P.permitted?(:shore,m,event,1,OpenStruct.new(x:20,y:39),**flags),"wrong stance")
check(!P.permitted?(:shore,m,event,1,hero,**flags.merge(bag: :other)),"no card")
global.step=:donated
check(!P.permitted?(:shore,m,event,1,hero,**flags),"too early")
global.step=:member
m.map_id=8084
check(!P.permitted?(:shore,m,event,1,hero,**flags),"other biome")
m.map_id=8083
check(!P.permitted?(:other,m,event,1,hero,**flags),"no fake third launch")
island=OpenStruct.new(name:"Island")
m.events[2]=island
check(P.permitted?(:island,m,island,2,OpenStruct.new(x:10,y:16),**flags.merge(facing:[10,15])),"return launch")
puts "BLUEBERRY_COASTAL_SWIM_FIXTURE_OK (#{$n} assertions, no native engine call)"
