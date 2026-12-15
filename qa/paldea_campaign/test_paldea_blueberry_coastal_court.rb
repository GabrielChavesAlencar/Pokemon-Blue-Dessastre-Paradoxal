require "ostruct"
module PaldeaBlueberryCampus
  module F
    def self.owner?(map,event,id,label); map.events[id].equal?(event) && event.name==label; end
  end
end
module PaldeaBlueberryLaceyTrial
  def self.member?(global,bag); global.member && bag==:card; end
end
BLUE_PALDEA_COASTAL_CLIFF="Climb".freeze
require_relative "paldea_blueberry_coastal_court"
P=PaldeaBlueberryCoastalCourt
global=OpenStruct.new(member:true)
hero=OpenStruct.new(x:14,y:19,direction:2)
m=OpenStruct.new(map_id:8083,events:{})
def m.valid?(x,y); x==14 && [19,21].include?(y); end
tile=Object.new
def tile.[](x,y,z); x==14 && z==0 ? {19=>385,20=>384,21=>385}[y] : 0; end
m.data=tile
e=OpenStruct.new(name:"Climb")
def e.at_coordinate?(x,y); [x,y]==[14,20]; end
m.events[1]=e
flags={global:global,bag: :card,earned:true,free:true}
$n=0
def check(ok,msg); abort msg unless ok; $n+=1; end
check(P.destination(m,e,1,hero,**flags)==[14,21],"climb signed destination")
check(P.destination(m,e,1,OpenStruct.new(x:14,y:21,direction:8),**flags)==[14,19],"return over same signed edge")
check(P.destination(m,e,1,hero,**flags.merge(earned:false)).nil?,"no Dragon Titan receipt")
check(P.destination(m,e,1,hero,**flags.merge(bag: :other)).nil?,"member card required")
check(P.destination(m,e,1,hero,**flags.merge(free:false)).nil?,"moving, surfing or busy")
global.member=false
check(P.destination(m,e,1,hero,**flags).nil?,"premature climb")
global.member=true
hero.direction=8
check(P.destination(m,e,1,hero,**flags).nil?,"wrong facing")
hero.direction=2
check(P.destination(m,e.dup,1,hero,**flags).nil?,"forged actor")
block=Object.new
def block.at_coordinate?(x,y); [x,y]==[14,21]; end
m.events[2]=block
check(P.destination(m,e,1,hero,**flags).nil?,"blocked landing")
m.events.delete(2)
m.map_id=8086
check(P.destination(m,e,1,hero,**flags).nil?,"unrelated map")
m.map_id=8083
def tile.[](x,y,z); 385; end
check(P.destination(m,e,1,hero,**flags).nil?,"unsigned cliff face")
check(P::CARDS.map { |q,choices| choices.length }==[3,3,3,3,3],"lost quiz content")
puts "BLUEBERRY_COASTAL_COURT_FIXTURE_OK (#{$n} assertions, no native engine call)"
