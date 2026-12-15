# The last Loyalty Plaza duel and the witnessed return of the Loyal Three.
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
