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

module PaldeaKitakamiCrystal
  module A
    STORE=:@state
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module D
    module S; end
    module G
      def self.base_ending?(g); g.finished; end
    end
    module F
      def self.owner?(map,event,id,name); event.id==id && event.name==name; end
    end
  end
  def self.ready?(g,b); !!b; end
  def self.phase(g); g.crystal; end
  def self.commit_for(key,g,before,val)
    return false unless A.current_state(g)==before
    g.instance_variable_set(A::STORE,before.merge(key=>val).freeze)
    true
  end
end
BLUE_PALDEA_KITAKAMI_REVIVAL={kieran:[8075,[9,10],"Kieran"],memorial:[8075,[10,9],"Monument"],hall:[8073,[14,12],"Caretaker"]}.freeze
module PaldeaKitakamiRevival
  C=PaldeaKitakamiCrystal
  A=C::A
  S=C::D::S
  KEY="paldea.story.teal_mask.loyalty_plaza.v1".freeze
  RETURNED=:PALDEA_RECOVERED_TEAL_MASK
  TEAM={
    before:[
      [:YANMA,26,:COMPOUNDEYES,[:QUICKATTACK,:AIRCUTTER,:SWIFT,:BUGBUZZ].freeze].freeze,
      [:GLIGAR,25,:HYPERCUTTER,[:AERIALACE,:BULLDOZE,:FURYCUTTER,:QUICKATTACK].freeze].freeze,
      [:CRAMORANT,25,:GULPMISSILE,[:DIVE,:PLUCK,:FURYATTACK,:SURF].freeze].freeze,
      [:DIPPLIN,26,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DOUBLEHIT,:DRAGONBREATH,:DEFENSECURL].freeze].freeze,
      [:POLIWHIRL,28,:WATERABSORB,[:LIQUIDATION,:BRICKBREAK,:TAKEDOWN,:MUDSHOT].freeze].freeze,
    ].freeze,
    after:[
      [:YANMEGA,68,:TINTEDLENS,[:BUGBUZZ,:AIRSLASH,:GIGADRAIN,:QUICKATTACK].freeze].freeze,
      [:GLIGAR,66,:HYPERCUTTER,[:EARTHQUAKE,:ROCKTOMB,:DUALWINGBEAT,:XSCISSOR].freeze].freeze,
      [:CRAMORANT,65,:GULPMISSILE,[:DIVE,:AIRSLASH,:THRASH,:SURF].freeze].freeze,
      [:DIPPLIN,69,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DRAGONPULSE,:ENERGYBALL,:DOUBLEHIT].freeze].freeze,
      [:POLIWRATH,71,:WATERABSORB,[:HYDROPUMP,:HAZE,:BRICKBREAK,:EARTHPOWER].freeze].freeze,
    ].freeze,
  }.freeze
  CASH={before:1232,after:3124}.freeze

  def self.phase(global)
    value=A.current_state(global)[KEY]
    raise ArgumentError,"Invalid Loyalty Plaza chapter" unless value.nil? || [:duel,:mask,:revived,:hall].include?(value)
    value
  end

  def self.place?(kind,map,event,id,hero)
    t=BLUE_PALDEA_KITAKAMI_REVIVAL[kind]
    return false unless t && map && hero
    mid,xy,label=t
    map.map_id==mid && [hero.x,hero.y]==xy && C::D::F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    C.ready?(global,bag) && C.phase(global)==:theft
  end

  def self.register
    sample=GameData::Item.try_get(:TOWNMAP) || GameData::Item.try_get(:ROTOMCATALOG)
    return false unless sample && sample.is_key_item?
    item=GameData::Item.try_get(RETURNED)
    if !item
      GameData::Item.register(id:RETURNED,real_name:"Máscara Verde Recuperada",real_name_plural:"Máscaras Verdes Recuperadas",
        real_description:"A máscara que Kieran devolveu na Praça da Lealdade.",pocket:sample.pocket,
        price:0,consumable:false,show_quantity:false,flags:["KeyItem","PaldeaKitakamiRecoveredTealMask"])
      item=GameData::Item.try_get(RETURNED)
    end
    item && item.is_key_item? && item.pocket==sample.pocket && item.flags.include?("PaldeaKitakamiRecoveredTealMask")
  end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,player:,still_here:,battle:)
    return :wrong_owner unless place?(:kieran,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global).nil?
    return :busy if @active
    return :need_party unless player && player.party.any?(&:able?)
    @active=true
    before=A.current_state(global)
    begin
      profile=C::D::G.base_ending?(global) ? :after : :before
      money=player.money
      verdict=battle.call(profile,TEAM.fetch(profile))
      return :unfinished unless [1,2].include?(verdict) && still_here.call && A.current_state(global)==before
      if verdict==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      begin
        player.money=money+CASH.fetch(profile)
        return :duel if C.commit_for(KEY,global,before,:duel)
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

  def self.progress(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:,register:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag)
    prior,target={kieran:[:duel,:mask],memorial:[:mask,:revived],hall:[:revived,:hall]}.fetch(kind)
    return :locked unless phase(global)==prior
    before=A.current_state(global)
    return :declined unless present.call(target)==true
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero) && A.current_state(global)==before
    return :missing_mask if kind!=:kieran && !bag.has?(RETURNED)
    return :no_space if kind==:kieran && !(register.call && (bag.has?(RETURNED) || bag.add(RETURNED)))
    C.commit_for(KEY,global,before,target) ? target : :wrong_owner
  end

  def self.on_act(id,event,kind)
    if kind==:kieran && phase($PokemonGlobal).nil?
      won=challenge(**C.live(id,event),player:$player,battle:-> (profile,roster) {
        S.trainer_battle(profile,roster,version:3,prompt:"Kieran: Você escondeu a verdade sobre o ogro. Quero batalhar antes de devolver a máscara.")
      })
      return won unless won==:duel
    end
    progress(kind,**C.live(id,event),register:method(:register),present:-> (step) {
      case step
      when :mask then pbMessage("Kieran devolve a máscara e vai embora. Algo começou a tremer no monumento.")
      when :revived then pbMessage("Os Três Leais retornam e fogem para o Salão de Kitakami. Carmine pede que você a encontre lá.")
      when :hall then pbMessage("Responsável: Os três saíram daqui com as máscaras da festa e seguiram para a gruta do ogro.")
      end
      true
    })
  end
end

PaldeaKitakamiRevival.register if defined?(GameData::Item)

R=PaldeaKitakamiRevival
$n=0
def check(v,msg); abort msg unless v; $n+=1; end
class Bag
  def initialize; @items=[]; end
  def has?(id); @items.include?(id); end
  def add(id); @items<<id; true; end
end
b=Bag.new
g=OpenStruct.new(crystal: :cluster,finished:true)
def ctx(g,b,key)
  mid,(x,y),label=BLUE_PALDEA_KITAKAMI_REVIVAL[key]
  {global:g,bag:b,map:OpenStruct.new(map_id:mid),event:OpenStruct.new(id:10,name:label),id:10,
   hero:OpenStruct.new(x:x,y:y),still_here:-> {true}}
end
k=ctx(g,b,:kieran)
m=ctx(g,b,:memorial)
h=ctx(g,b,:hall)
p=OpenStruct.new(money:62,party:[OpenStruct.new(able?:true)])
yes=-> (_) {true}
reg=-> {true}
check(R.challenge(**k,player:p,battle:-> (*) {abort "Duel without theft"})==:locked,"Theft prerequisite not enforced")
g.crystal=:theft
check(R.challenge(**k,player:p,battle:-> (_profile,_team) {2})==:lost && p.money==62,"Losing advanced")
check(R.progress(:memorial,**m,present:yes,register:reg)==:locked,"Awakening skipped mask")
check(R.challenge(**k,player:p,battle:-> (profile,team) {
  check(profile==:after && team.map{|z|z[0,2]}==[[:YANMEGA,68],[:GLIGAR,66],[:CRAMORANT,65],[:DIPPLIN,69],[:POLIWRATH,71]],"After ending roster")
  1
})==:duel && p.money==3186,"Victory or payout")
check(R.progress(:kieran,**k,present:yes,register:-> {false})==:no_space,"Bag failure skipped award")
check(R.progress(:kieran,**k,present:yes,register:reg)==:mask && b.has?(R::RETURNED),"Mask not returned")
check(R.progress(:kieran,**k,present:yes,register:reg)==:locked,"Duplicate mask")
check(R.progress(:memorial,**m.merge(id:99),present:yes,register:reg)==:wrong_owner,"Remote memorial")
check(R.progress(:hall,**h,present:yes,register:reg)==:locked,"Hall too early")
check(R.progress(:memorial,**m,present:yes,register:reg)==:revived,"No physical awakening")
check(R.progress(:hall,**h,present:yes,register:reg)==:hall,"Caretaker did not advance")
puts "KITAKAMI_REVIVAL_FIXTURE_OK (#{$n} assertions)"

check(R.progress(:hall,**h,present:yes,register:reg)==:locked,"Caretaker sequence repeated")
check(!defined?(PaldeaKitakamiMasks),"Loyal Three pre-armed")
puts "WINDOWS_KITAKAMI_REVIVAL_RULES_OK #{$n}"
