require "ostruct"
module PaldeaBlueberryPlazaStory
  INVITE="invited"
  module A
    STORE=:@ledger
    def self.current_state(global); global.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(map,event,id,label); event.id==id && event.name==label; end
  end
  def self.ready?(global,bag); global.credited && bag==:card; end
  def self.won?(global); global.carmine; end
end
BLUE_PALDEA_BB_CAMPUS={
  club_drayton:[8088,[18,18],"club"],
  support_terminal:[8088,[7,14],"pc"],
  cafeteria_drayton:[8090,[15,11],"cafeteria"],
}.freeze
require_relative "paldea_blueberry_campus"
C=PaldeaBlueberryCampus
$n=0
def check(value,msg)
  abort msg unless value
  $n+=1
end
global=OpenStruct.new(credited:true,carmine:false)
global.instance_variable_set(:@ledger,{"unrelated"=>54,"invited"=>true}.freeze)
base={global:global,map:OpenStruct.new(map_id:8088),event:OpenStruct.new(id:3,name:"club"),id:3,
      hero:OpenStruct.new(x:18,y:18),bag: :card,still_here:-> {true}}
yes=-> (_) {true}
check(C.perform(:club_drayton,**base,confirm:yes)==:locked,"Missing Carmine gate")
global.carmine=true
check(C.room_available?(:club,global,:card) && C.room_available?(:dorm,global,:card),"Campus reception routes")
check(!C.room_available?(:cafeteria,global,:card) && !C.room_available?(:classroom,global,:card),"Early rooms opened")
check(C.perform(:club_drayton,**base.merge(id:8),confirm:yes)==:wrong_owner,"Wrong club NPC")
check(C.perform(:club_drayton,**base,confirm:yes)==:club && C.state(global)=={step: :club,bp:200},"Initial 200 BP")
check(C.perform(:club_drayton,**base,confirm:yes)==:already_done && C.state(global)[:bp]==200,"Duplicate BP")
pc=base.merge(event:OpenStruct.new(id:4,name:"pc"),id:4,hero:OpenStruct.new(x:7,y:14))
check(C.perform(:support_terminal,**pc,confirm:-> (_) {false})==:declined && C.state(global)[:bp]==200,"Decline spent BP")
check(C.perform(:support_terminal,**pc,confirm:yes)==:donated && C.state(global)[:bp]==50,"Wrong balance")
check(C.perform(:support_terminal,**pc,confirm:yes)==:already_done && C.state(global)[:bp]==50,"Double spend")
check(C.room_available?(:cafeteria,global,:card) && !C.room_available?(:classroom,global,:card),"Cafeteria gate")
cafe=base.merge(map:OpenStruct.new(map_id:8090),event:OpenStruct.new(id:4,name:"cafeteria"),id:4,
                 hero:OpenStruct.new(x:15,y:11))
check(C.perform(:cafeteria_drayton,**cafe,confirm:yes)==:member && C.state(global)[:bp]==50,"Registration")
check(global.instance_variable_get(:@ledger)["unrelated"]==54,"A different flag was lost")
check(C.perform(:cafeteria_drayton,**cafe,confirm:yes)==:already_done,"Duplicate welcome")
puts "BLUEBERRY_CAMPUS_FIXTURE_OK (#{$n} assertions)"
