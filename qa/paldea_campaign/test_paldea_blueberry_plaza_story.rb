require "ostruct"
module PaldeaBlueberryCoastalClass
  module A
    STORE=:@test
    def self.current_state(global); global.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(map,event,id,label)
      event && event.id==id && event.name==label
    end
  end
  def self.open?(global,bag); global.open && bag==:card; end
  def self.lesson(global); global.lesson; end
end
BLUE_PALDEA_BB_PLAZA_STORY={
  carmine:[8086,[24,23],"physical Carmine"],
  drayton:[8086,[24,24],"physical Drayton"],
}.freeze
require_relative "paldea_blueberry_plaza_story"
Story=PaldeaBlueberryPlazaStory
$asserted=0
def check(condition,label)
  abort label unless condition
  $asserted+=1
end
Global=Struct.new(:open,:lesson)
Map=Struct.new(:map_id)
Hero=Struct.new(:x,:y)
Event=Struct.new(:id,:name)
Mon=Struct.new(:able?)
Player=Struct.new(:party,:money) do
  def heal_party; self.party=[Mon.new(true)]; end
end
global=Global.new(true,{completed:false})
player=Player.new([Mon.new(true),Mon.new(true)],17)
hero=Hero.new(24,23)
event=Event.new(18,"physical Carmine")
base={global:global,map:Map.new(8086),event:event,id:18,hero:hero,bag: :card,still_here:-> {true}}
cannot=-> (_) {abort "An unauthorised battle started"}
check(Story.challenge(**base,player:player,battle:cannot)==:locked,"Attendance alone advanced plot")
global.lesson[:completed]=true
check(Story.challenge(**base.merge(map:Map.new(8083)),player:player,battle:cannot)==:wrong_owner,"Remote event advanced plot")
check(Story.challenge(**base.merge(bag:nil),player:player,battle:cannot)==:locked,"Missing Indigo key")
check(Story.challenge(**base.merge(id:19),player:player,battle:cannot)==:wrong_owner,"Alias actor invoked battle")
check(Story.challenge(**base,player:Player.new([Mon.new(true)],8),battle:cannot)==:need_two,"Single able participant started doubles")
check(Story.challenge(**base,player:player,battle:-> (_) {0})==:unfinished && !Story.won?(global),"Incomplete duel advanced")
check(Story.challenge(**base,player:player,battle:-> (_) {2})==:lost && !Story.won?(global) && player.money==17,"Defeat advanced or paid")
check(Story.challenge(**base,player:player,battle:-> (_) {global.instance_variable_set(:@test,{external:true});1})==:unfinished &&
      !Story.won?(global),"Concurrent story flags were overwritten")
invite=base.merge(event:Event.new(19,"physical Drayton"),id:19,hero:Hero.new(24,24))
check(Story.invite(**invite,present:-> {abort "Drayton unlocked early"})==:locked,"Carmine victory was optional")
result=Story.challenge(**base,player:player,battle:-> (roster) {
  check(roster.map { |r| r[0,3] }==[
    [:MIGHTYENA,74,:INTIMIDATE],[:TOUCANNON,74,:SHEERFORCE],[:SCRAFTY,74,:INTIMIDATE],[:SINISTCHA,75,:HOSPITALITY]
  ],"Original four-mon roster changed")
  check(roster.last[4,2]==[:OCCABERRY,:GRASS],"Sinistcha is missing the original item or Tera")
  1
})
check(result==:won && player.money==6017 && Story.won?(global),"Victory or payout failed")
check(global.instance_variable_get(:@test)[:external],"Victory overwrote a separate flag")
check(Story.challenge(**base,player:player,battle:cannot)==:already_done && player.money==6017,"Repeat paid twice")
check(Story.invite(**invite.merge(still_here:-> {false}),present:-> {true})==:wrong_owner,"Remote Drayton")
check(Story.invite(**invite,present:-> {false})==:declined && !global.instance_variable_get(:@test)[Story::INVITE],"Decline still advanced")
check(Story.invite(**invite,present:-> {true})==:recorded && global.instance_variable_get(:@test)[Story::INVITE],"Dialogue didn't record")
check(Story.invite(**invite,present:-> {abort "Repeated intro"})==:already_done,"Duplicate introduction")
puts "BLUEBERRY_PLAZA_STORY_FIXTURE_OK (#{$asserted} assertions)"
