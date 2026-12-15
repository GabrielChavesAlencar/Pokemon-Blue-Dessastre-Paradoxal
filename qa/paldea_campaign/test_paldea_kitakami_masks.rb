require "ostruct"
module PaldeaKitakamiRevival
  RETURNED=:RESTORED
  module A
    STORE=:@story
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module C
    module D
      module F
        def self.owner?(map,event,id,name); event.id==id && event.name==name; end
      end
      module G
        def self.base_ending?(g); g.finished; end
      end
    end
    def self.commit_for(k,g,old,new)
      return false unless PaldeaKitakamiRevival::A.current_state(g)==old
      g.instance_variable_set(:@story,old.merge(k=>new).freeze)
      true
    end
  end
  def self.phase(gl); gl.hall; end
  def self.ready?(gl,bag); !!bag; end
end
BLUE_PALDEA_KITAKAMI_MASKS=[:raid,:ogerpon,:clue_west,:clue_water,:clue_peak,:okidogi,:munkidori,:flee,:fezandipiti]
  .each_with_index.to_h { |n,i| [n,[8070+i,[i,5],n.to_s]] }
require_relative "paldea_kitakami_masks"
H=PaldeaKitakamiMasks
$n=0
def check(v,msg); abort msg unless v; $n+=1; end
class Bag
  def initialize; @items=[:RESTORED]; end
  def has?(key); @items.include?(key); end
  def add(key); @items<<key; true; end
  def remove(key); !!@items.delete(key); end
end
g=OpenStruct.new(hall: :revived,finished:true)
b=Bag.new
p=OpenStruct.new(party:[OpenStruct.new(able?:true)])
yes=-> (_kind,_change) {true}
item=-> (kind) {kind}
def ctx(kind,g,b)
  mid,(x,y),n=BLUE_PALDEA_KITAKAMI_MASKS[kind]
  {global:g,bag:b,map:OpenStruct.new(map_id:mid),event:OpenStruct.new(id:2,name:n),id:2,
   hero:OpenStruct.new(x:x,y:y),still_here:-> {true}}
end
check(H.challenge(:raid,**ctx(:raid,g,b),player:p,battle:-> (*) {abort "Early den fight"})==:locked,"Skipped caretaker")
g.hall=:hall
check(H.challenge(:raid,**ctx(:raid,g,b),player:p,battle:-> (_a,_b,_c) {4})==:unfinished,"An apparent catch advanced")
check(H.challenge(:raid,**ctx(:raid,g,b),player:p,battle:-> (who,prof,foe) {
  check(who==:raid && prof==:after && foe[0,2]==[:MUNKIDORI,70],"Den roster")
  1
})==:won,"Den not repelled")
check(H.act(:ogerpon,**ctx(:ogerpon,g,b),present:yes,item:item)=={step: :returned} && !b.has?(:RESTORED),"Mask wasn't handed back")
check(H.act(:ogerpon,**ctx(:ogerpon,g,b),present:yes,item:item)==:need_clues,"Skipped witnesses")
[:clue_water,:clue_peak,:clue_west].each do |k|
  check(H.act(k,**ctx(k,g,b),present:yes,item:item).is_a?(Hash),"Lost local witness")
end
check(H.act(:ogerpon,**ctx(:ogerpon,g,b),present:yes,item:item)=={step: :hunt},"Squad ready")
check(H.challenge(:fezandipiti,**ctx(:fezandipiti,g,b),player:p,battle:-> (*) {abort "Skipped initial flight"})==:locked,"Fezandipiti flight skipped")
check(H.act(:flee,**ctx(:flee,g,b),present:yes,item:item)=={flown:true},"Flight story did not record")
[:fezandipiti,:okidogi,:munkidori].each do |k|
  check(H.challenge(k,**ctx(k,g,b),player:p,battle:-> (_a,_b,foe) {foe[1]==85 ? 1 : 2})==:won,"Bad native Titan credit")
  check(H.act(k,**ctx(k,g,b),present:yes,item:item).is_a?(Hash) && b.has?(k),"Mask not claimed")
  check(H.act(k,**ctx(k,g,b),present:yes,item:item)==:locked,"Duplicate mask")
end
check(H.state(g)[:step]==:all && H.state(g)[:held].sort==H::HUNTS.sort,"All three unique masks required")
puts "KITAKAMI_MASK_HUNT_FIXTURE_OK (#{$n} assertions)"
