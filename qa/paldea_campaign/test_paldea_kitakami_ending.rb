require "ostruct"
module PaldeaExpansionGate
  TEAL_MASK_ENDING=:true_teal_ending
end
module PaldeaKitakamiMasks
  module A
    STORE=:@story
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module C
    module D
      module G
        def self.base_ending?(g); g.finished_base; end
      end
      module S
        module S
          def self.owner?(map,event,id,hero)
            map.map_id==8063 && event.id==id && event.name=="Farewell" && hero.x==44
          end
        end
      end
      module F
        def self.owner?(map,event,id,name); event.id==id && event.name==name; end
      end
    end
    def self.commit_for(key,global,old,new)
      return false unless PaldeaKitakamiMasks::A.current_state(global)==old
      global.instance_variable_set(:@story,old.merge(key=>new).freeze)
      true
    end
  end
  def self.place?(kind,map,event,id,hero)
    kind==:ogerpon && map.map_id==8078 && hero.x==11 && hero.y==9 && event.name=="Ogerpon" && event.id==id
  end
  def self.ready?(g,b); g.hall && !!b; end
  def self.state(g); {step:g.hunt}; end
end
BLUE_PALDEA_KITAKAMI_ENDING={
  apology:[8063,[18,17],"Mossui"],kieran:[8076,[94,50],"Kieran"],carmine:[8075,[13,10],"Carmine"]
}.freeze
require_relative "paldea_kitakami_ending"
E=PaldeaKitakamiEnding
$n=0
def check(value,msg); abort msg unless value; $n+=1; end
g=OpenStruct.new(hall:true,hunt: :hunt,finished_base:false)
legacy={some_other_region:true}.freeze
g.instance_variable_set(:@story,legacy)
p=OpenStruct.new(party:[OpenStruct.new(able?:true)],money:3)
def scene(g,mid,x,y,label)
  {global:g,map:OpenStruct.new(map_id:mid),event:OpenStruct.new(id:4,name:label),id:4,
   hero:OpenStruct.new(x:x,y:y),bag: :bag,still_here:-> {true}}
end
m=scene(g,8063,18,17,"Mossui")
k=scene(g,8076,94,50,"Kieran")
o=scene(g,8078,11,9,"Ogerpon")
c=scene(g,8075,13,10,"Carmine")
f=scene(g,8063,44,10,"Farewell")
check(E.progress(:apology,**m,present:-> (_) {true})==:locked,"Skipped masks")
g.hunt=:all
check(E.progress(:apology,**m,present:-> (_) {true})==:apology,"Mossui apology")
check(E.duel(:kieran,**k,player:p,battle:-> (_a,_b,_c){2})==:lost && p.money==3,"Kieran defeat advanced")
check(E.duel(:kieran,**k,player:p,battle:-> (_a,_b,_c){1})==:duel && p.money==1675,"Kieran battle")
forms=[]
check(E.ogerpon(**o,player:p,present:-> {true},capture:-> (_) {abort "Capture before all masks"},battle:-> (profile,row) {
  check(profile==:before,"Wrong early profile")
  forms<<row[0]
  forms.length==2 ? 2 : 1
})==:lost && E.state(g)[:mask]==1,"A failed form advanced")
check(E.ogerpon(**o,player:p,present:-> {false},capture:-> (_) {abort "Capture without choice"},battle:-> (_profile,row) {
  forms<<row[0]
  1
})==:declined && forms==[2,1,1,3,0],"Wrong chronological mask order or retry")
check(E.ogerpon(**o,player:p,present:-> {true},capture:-> (_) {nil},battle:-> (*) {abort "Four phases already resolved"})==:no_space,
      "Full storage should preserve the retry")
check(E.ogerpon(**o,player:p,present:-> {true},capture:-> (_) {42},battle:-> (*) {abort "Replayed completed masks"})==:caught &&
      E.state(g)[:personal_id]==42,"Native capture receipt required")
check(!g.instance_variable_get(:@story)[E::CREDIT],"Credits before farewell")
check(E.progress(:farewell,**f,present:-> (_) {true})==:locked,"Skipped Carmine")
check(E.duel(:carmine,**c,player:p,battle:-> (_a,_b,_c){1})==:farewell,"Farewell battle")
check(E.progress(:farewell,**f,present:-> (_) {true})==:ended && g.instance_variable_get(:@story)[E::CREDIT]==true,"Teal ending flag")
check(g.instance_variable_get(:@story)[:some_other_region],"Unrelated region state changed")
check(E.progress(:farewell,**f,present:-> (_) {true})==:locked,"Duplicate credits")
puts "KITAKAMI_ENDING_FIXTURE_OK (#{$n} assertions)"
