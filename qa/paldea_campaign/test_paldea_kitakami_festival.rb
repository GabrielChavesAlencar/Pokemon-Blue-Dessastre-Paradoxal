require "ostruct"
module PaldeaKitakamiDen
  VISIT=:visited
  module A
    STORE=:@fs
    def self.current_state(global); global.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(map,event,id,name); event.id==id && event.name==name; end
  end
  module G
    def self.base_ending?(gl); gl.champ; end
  end
  def self.ready?(g,b); g.fieldwork && b; end
end
BLUE_PALDEA_KITAKAMI_FESTIVAL={family:[8063,[4,8],"Home"],carmine:[8063,[3,10],"Duel"],
  booth:[8073,[9,12],"Basket"],ogerpon:[8073,[12,19],"Mask"],
  red:[8073,[10,11],"Red"],green:[8073,[13,11],"Green"],
  blue:[8073,[10,14],"Blue"],orange:[8073,[13,12],"Orange"]}.freeze
require_relative "paldea_kitakami_festival"
F=PaldeaKitakamiFestival
$n=0
def check(ok,msg)
  abort msg unless ok
  $n+=1
end
class Bag
  def initialize; @stock=[]; end
  def has?(key); @stock.include?(key); end
  def add(key); @stock<<key; true; end
  def remove(key); !!@stock.delete(key); end
end
bag=Bag.new
global=OpenStruct.new(fieldwork:true,champ:false)
context={global:global,bag:bag,id:2,still_here:-> {true}}
def scene(context,who)
  mid,(x,y),label=BLUE_PALDEA_KITAKAMI_FESTIVAL[who]
  context.merge(map:OpenStruct.new(map_id:mid),event:OpenStruct.new(id:context[:id],name:label),
                hero:OpenStruct.new(x:x,y:y))
end
talk=-> (_) {true}
items=-> {true}
home=scene(context,:family)
challenge=scene(context,:carmine)
player=OpenStruct.new(party:[OpenStruct.new(able?:true)],money:4)
check(F.family(**home,talk:talk,items:items)==:locked && !bag.has?(F::STYLE),"Gave style card before Den")
global.instance_variable_set(:@fs,{visited:true,separate:true}.freeze)
check(F.family(**home,talk:talk,items:items)==:prepared && bag.has?(F::STYLE),"Physical mask maker did not prepare")
check(F.family(**home,talk:talk,items:items)==:already_done,"Style card duplicated")
check(F.challenge(**challenge,player:player,battle:-> (_,_) {2})==:lost && player.money==4,"Lost duel advanced")
check(F.challenge(**challenge,player:player,battle:-> (profile,roster) {
  check(profile==:before && roster.map { |r|r[0] }==[:MORPEKO,:SWADLOON,:MIGHTYENA,:POLTCHAGEIST],"Original rival party mismatch")
  1
})==:duel_won && player.money==1068,"Won duel did not record")
booth=scene(context,:booth)
mask=scene(context,:ogerpon)
check(F.mask(**mask,talk:-> {true},items:items)==:locked,"Mask before the game")
check(F.round(:booth,**booth,now:4)==:started,"Round did not start")
check(F.round(:red,**scene(context,:red),now:80)==:expired,"Round clock not enforced")
check(F.round(:booth,**booth,now:81)==:started,"Round not reset")
check(F.round(:blue,**scene(context,:blue),now:82)==:popped,"Physical balloon did not register")
check(F.round(:blue,**scene(context,:blue),now:83)==:already_popped,"Duplicate balloon")
check(F.round(:booth,**booth,now:84)==:incomplete,"Reduced objective")
[:red,:green,:orange].each { |k| check(F.round(k,**scene(context,k),now:85)==:popped,"Missing balloon #{k}") }
check(F.round(:booth,**booth,now:86)==:game_won,"Basket did not complete")
check(F.mask(**mask,talk:-> {true},items:items)==:mask_found && bag.has?(F::BROKEN),"Mask not retrieved")
check(F.family(**home,talk:talk,items:items)==:grandpa && !bag.has?(F::BROKEN),"Mask not left for repair")
check(global.instance_variable_get(:@fs)[:separate],"Festival overwrote other story")
puts "KITAKAMI_FESTIVAL_FIXTURE_OK (#{$n} assertions)"
