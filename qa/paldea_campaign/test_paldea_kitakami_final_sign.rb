require "ostruct"
module PaldeaKitakamiFestival
  def self.phase(gl); gl.fest; end
  module D
    def self.ready?(gl,bag); gl.den && bag==:roto; end
    module G
      def self.base_ending?(gl); gl.champion; end
    end
    module F
      def self.owner?(map,event,id,label); event.id==id && event.name==label; end
    end
    module S
      module A
        STORE=:@story
        def self.current_state(gl); gl.instance_variable_get(STORE) || {}; end
      end
      module S
        def self.owner?(map,event,id,hero); map.map_id==8063 && event.name=="Caretaker" && event.id==id && hero.x==44; end
      end
      def self.place?(kind,map,event,id,hero)
        kind==:kieran && map.map_id==8063 && event.name=="Mossui Kieran" && event.id==id && hero.x==16
      end
    end
  end
end
BLUE_PALDEA_KITAKAMI_FINAL_SIGN={
  to_fields:[8065,[2,22],"Go west"],from_fields:[8066,[58,95],"Return"],
  kieran:[8069,[32,31],"Duel"],photo:[8069,[33,31],"Board"]
}.freeze
require_relative "paldea_kitakami_final_sign"
F=PaldeaKitakamiFinalSign
$n=0
def check(ok,msg)
  abort msg unless ok
  $n+=1
end
gl=OpenStruct.new(fest: :mask_found,den:true,champion:false)
def scene(gl,mid,x,y,label)
  {global:gl,map:OpenStruct.new(map_id:mid),event:OpenStruct.new(id:17,name:label),id:17,hero:OpenStruct.new(x:x,y:y),
   bag: :roto,still_here:-> {true}}
end
go=scene(gl,8065,2,22,"Go west")
returning=scene(gl,8066,58,95,"Return")
hint=scene(gl,8063,16,18,"Mossui Kieran")
fight=scene(gl,8069,32,31,"Duel")
photo=scene(gl,8069,33,31,"Board")
rest=scene(gl,8063,44,10,"Caretaker")
y=-> (_) {true}
check(!F.transfer(:to_fields,**go) && F.transfer(:from_fields,**returning),"Story fence or return failed")
check(F.progress(:hint,**hint,present:y)==:locked,"Mask hand-in skipped")
gl.fest=:grandpa
check(!F.transfer(:to_fields,**go),"Hint skipped")
check(F.progress(:hint,**hint,present:y)==:hint && F.transfer(:to_fields,**go),"Hint should open the west path")
check(F.progress(:photo,**photo,present:y)==:locked,"Picture preempted win")
p=OpenStruct.new(money:11,party:[OpenStruct.new(able?:true)])
check(F.challenge(**fight,player:p,battle:-> (_profile,_team) {2})==:lost && p.money==11 && F.phase(gl)==:hint,"Defeat advanced")
gl.champion=true
check(F.challenge(**fight,player:p,battle:-> (profile,team){
  check(profile==:after && team.map{|row|row[0,2]}==[[:YANMA,64],[:FURRET,64],[:POLIWRATH,66],[:DIPPLIN,67]],"Roster mismatch")
  1
})==:duel && p.money==2959,"Win did not persist")
check(F.progress(:photo,**photo.merge(id:99),present:y)==:wrong_owner,"Phantom board")
check(F.progress(:photo,**photo,present:y)==:photo,"Photo not registered")
healed=false
check(F.progress(:rest,**rest,present:y,healer:-> {healed=true})==:rest && healed,"Caretaker closure missing")
puts "KITAKAMI_FINAL_SIGN_FIXTURE_OK (#{$n} assertions)"
