require "ostruct"
module PaldeaKitakamiSigns
  ORDER=[:loyalty_sign,:hall_sign].freeze
  module S
    def self.study_ready?(global,bag); global.studied && bag==:roto; end
  end
  module A
    STORE=:@story
    def self.current_state(global); global.instance_variable_get(STORE) || {}; end
  end
  module G
    def self.base_ending?(global); global.ended; end
  end
  module F
    def self.owner?(map,event,id,label); event.id==id && event.name==label; end
  end
  def self.duel?(global); global.first_duel; end
  def self.photos(global); global.photos; end
end
BLUE_PALDEA_KITAKAMI_DEN={kieran:[8076,[97,49],"Kieran"],survey:[8078,[10,9],"Survey"]}.freeze
require_relative "paldea_kitakami_den"
D=PaldeaKitakamiDen
$count=0
def check(value,why)
  abort why unless value
  $count+=1
end
global=OpenStruct.new(studied:true,first_duel:true,ended:false,photos:[:loyalty_sign])
player=OpenStruct.new(party:[OpenStruct.new(able?:true)],money:21)
hero=OpenStruct.new(x:97,y:49)
ev=OpenStruct.new(id:32,name:"Kieran")
kw={global:global,map:OpenStruct.new(map_id:8076),event:ev,id:32,hero:hero,player:player,
    bag: :roto,still_here:-> {true}}
deny=-> (*_) {abort "Fight not supposed to start"}
check(D.challenge(**kw,battle:deny)==:locked,"Missing Hall photo did not lock the duel")
global.photos<<:hall_sign
check(D.challenge(**kw.merge(map:OpenStruct.new(map_id:8080)),battle:deny)==:wrong_owner,"Other mountain map fought")
check(D.challenge(**kw.merge(id:11),battle:deny)==:wrong_owner,"Someone else started Kieran")
check(D.challenge(**kw.merge(bag:nil),battle:deny)==:locked,"No Roto-Stick")
check(D.challenge(**kw,battle:-> (profile,roster) {
  check(profile==:before && roster.map { |mon| mon[0,2] }==[[:POLIWAG,15],[:YANMA,16],[:FURRET,16]],"Early roster")
  2
})==:lost && player.money==21,"Lost battle opened the Den")
sc=kw.reject { |k,_| k==:player }.merge(map:OpenStruct.new(map_id:8078),event:OpenStruct.new(id:18,name:"Survey"),
        id:18,hero:OpenStruct.new(x:10,y:9))
check(D.search(**sc,present:-> {abort "Early Den inspection"})==:locked,"Denied visit despite defeat")
global.ended=true
check(D.challenge(**kw,battle:-> (profile,roster) {
  check(profile==:after && roster.map { |mon| mon[0,2] }==[[:FURRET,62],[:YANMA,62],[:POLIWHIRL,66]],"Champion roster")
  1
})==:won && player.money==2925,"Genuine victory did not reward and unlock")
check(D.challenge(**kw,battle:deny)==:already_done && player.money==2925,"Duplicate reward")
check(D.search(**sc,present:-> {true})==:recorded && global.instance_variable_get(:@story)[D::VISIT],"Physical visit did not persist")
check(D.search(**sc,present:-> {false})==:already_done,"Visit is not idempotent")
puts "KITAKAMI_DEN_FIXTURE_OK (#{$count} assertions)"
