# Minimal fixture helper for the Windows game DLL (Ruby stdlib is not vendored).
class OpenStruct
  def initialize(**fields);@fields=fields;end
  def method_missing(key,*args)
    if key.to_s.end_with?("=") && args.size==1
      @fields[key.to_s.delete_suffix("=").to_sym]=args[0]
    elsif args.empty? && @fields.key?(key)
      @fields.fetch(key)
    else
      super
    end
  end
end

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
module PaldeaKitakamiFinalSign
  F=PaldeaKitakamiFestival
  D=F::D
  S=D::S
  A=S::A
  KEY="paldea.story.teal_mask.final_board.v1".freeze
  STAGES=[:hint,:duel,:photo,:rest].freeze
  PORTALS=[:to_fields,:from_fields,:to_paradise,:from_paradise].freeze
  CASH={before:1100,after:2948}.freeze
  TEAM={
    before:[
      [:YANMA,22,:COMPOUNDEYES,[:QUICKATTACK,:AIRCUTTER,:SWIFT,:STRUGGLEBUG].freeze].freeze,
      [:POLIWHIRL,22,:WATERABSORB,[:WATERPULSE,:TAKEDOWN,:MUDSHOT,:HAZE].freeze].freeze,
      [:FURRET,23,:RUNAWAY,[:TAKEDOWN,:DIG,:BABYDOLLEYES,:SLASH].freeze].freeze,
      [:DIPPLIN,25,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DOUBLEHIT,:DRAGONBREATH,:DEFENSECURL].freeze].freeze,
    ].freeze,
    after:[
      [:YANMA,64,:COMPOUNDEYES,[:BUGBUZZ,:AIRCUTTER,:GIGADRAIN,:QUICKATTACK].freeze].freeze,
      [:FURRET,64,:FRISK,[:SUCKERPUNCH,:DOUBLEEDGE,:TIDYUP,:SUPERFANG].freeze].freeze,
      [:POLIWRATH,66,:WATERABSORB,[:HYDROPUMP,:HAZE,:BRICKBREAK,:EARTHPOWER].freeze].freeze,
      [:DIPPLIN,67,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DRAGONPULSE,:ENERGYBALL,:DOUBLEHIT].freeze].freeze,
    ].freeze,
  }.freeze

  def self.phase(global)
    v=A.current_state(global)[KEY]
    raise ArgumentError,"Invalid third board phase" unless v.nil? || STAGES.include?(v)
    v
  end

  def self.place?(kind,map,event,id,hero)
    spec=BLUE_PALDEA_KITAKAMI_FINAL_SIGN[kind]
    return false unless spec && hero && map
    mid,xy,label=spec
    map.map_id==mid && [hero.x,hero.y]==xy && D::F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    F.phase(global)==:grandpa && D.ready?(global,bag)
  end

  def self.record(global,before,step)
    return false unless A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(KEY=>step).freeze)
    true
  end

  def self.transfer(kind,global:,map:,event:,id:,hero:,bag:,still_here:)
    return false unless PORTALS.include?(kind) && still_here.call && place?(kind,map,event,id,hero)
    return true if [:from_fields,:from_paradise].include?(kind)
    ready?(global,bag) && !!phase(global)
  end

  def self.progress(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:,healer:nil)
    valid=-> {
      case kind
      when :hint then S.place?(:kieran,map,event,id,hero)
      when :rest then S::S.owner?(map,event,id,hero)
      when :photo then place?(:photo,map,event,id,hero)
      else false
      end
    }
    return :wrong_owner unless valid.call && still_here.call
    return :locked unless ready?(global,bag)
    prior={hint:nil,photo: :duel,rest: :photo}.fetch(kind)
    return :locked unless phase(global)==prior
    before=A.current_state(global)
    return :declined unless present.call(kind)==true
    return :wrong_owner unless valid.call && still_here.call && A.current_state(global)==before
    if kind==:rest
      return :locked unless healer
      healer.call
    end
    record(global,before,kind) ? kind : :wrong_owner
  end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:)
    return :wrong_owner unless place?(:kieran,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global)==:hint
    return :busy if @active
    return :need_party unless player && player.party.any?(&:able?)
    @active=true
    before=A.current_state(global)
    begin
      profile=D::G.base_ending?(global) ? :after : :before
      money=player.money
      verdict=battle.call(profile,TEAM.fetch(profile))
      return :unfinished unless [1,2].include?(verdict) && still_here.call && A.current_state(global)==before
      if verdict==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      begin
        player.money=money+CASH.fetch(profile)
        return :duel if record(global,before,:duel)
      rescue StandardError
        player.money=money
        raise
      end
      player.money=money
      :unfinished
    ensure
      @active=false
    end
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.pass?(id,event,kind); transfer(kind,**live(id,event)); end

  def self.story(id,event,kind)
    progress(kind,**live(id,event),healer:-> { $player.heal_party },present:-> (step) {
      case step
      when :hint
        pbMessage("Kieran: Vamos terminar a tarefa. Vá a oeste pelos pomares, atravesse os Campos Tristões e me encontre em Paradise Barrens.")
        true
      when :photo then pbConfirmMessage("Registrar a terceira placa com o Roto-Stick?")
      when :rest then pbConfirmMessage("Responsável: Terminou as três fotos! Quer descansar no Centro?")
      else false
      end
    })
  end

  def self.battle_here(id,event)
    result=challenge(**live(id,event),player:$player,battle:-> (profile,roster) {
      S.trainer_battle(profile,roster,version:2,prompt:"Kieran: Eu já conhecia as lendas sobre o ogro. Quero batalhar antes da foto.")
    })
    pbMessage("Kieran: Podemos tirar a última foto agora.") if result==:duel
    result
  end
end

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

check(F.progress(:photo,**photo,present:y)==:locked,"Photo repeated after rest")
check(!defined?(PaldeaKitakamiCrystal),"Crystal Pool pre-armed")
puts "WINDOWS_KITAKAMI_THIRD_RULES_OK #{$n}"
