# Recover each of the three Ogerpon masks through a genuine non-catchable encounter.
module PaldeaKitakamiMasks
  R=PaldeaKitakamiRevival
  C=R::C
  A=R::A
  STATE="paldea.story.teal_mask.masks_hunt.v1".freeze
  HUNTS=[:okidogi,:munkidori,:fezandipiti].freeze
  CLUES=[:clue_west,:clue_water,:clue_peak].freeze
  STOCK={okidogi: :CORNERSTONEMASK,munkidori: :WELLSPRINGMASK,fezandipiti: :HEARTHFLAMEMASK}.freeze
  # Native held items when they exist in the compiled donor, otherwise a unique safe story item.
  FALLBACK={okidogi: :PALDEA_CORNERSTONE_MASK,munkidori: :PALDEA_WELLSPRING_MASK,
            fezandipiti: :PALDEA_HEARTHFLAME_MASK}.freeze
  OWNER="PaldeaKitakamiMasksHunt".freeze
  ROSTERS={
    raid:[:MUNKIDORI,[30,[:CONFUSION,:CLEARSMOG,:PSYBEAM,:SPITE].freeze].freeze,
                     [70,[:PSYCHIC,:SLUDGEWAVE,:NASTYPLOT,:FUTURESIGHT].freeze].freeze].freeze,
    okidogi:[:OKIDOGI,[35,[:BITE,:POISONFANG,:LOWKICK,:BRUTALSWING].freeze].freeze,
                      [85,[:CRUNCH,:CLOSECOMBAT,:BRUTALSWING,:POISONJAB].freeze].freeze].freeze,
    munkidori:[:MUNKIDORI,[35,[:BITE,:CLEARSMOG,:PSYBEAM,:SPITE].freeze].freeze,
                         [85,[:PSYCHIC,:SLUDGEWAVE,:SHADOWBALL,:NASTYPLOT].freeze].freeze].freeze,
    fezandipiti:[:FEZANDIPITI,[35,[:QUICKATTACK,:WINGATTACK,:POISONJAB,:DAZZLINGGLEAM].freeze].freeze,
                             [85,[:CROSSPOISON,:PLAYROUGH,:DUALWINGBEAT,:DAZZLINGGLEAM].freeze].freeze].freeze,
  }.freeze
  EMPTY={step: :awaiting_den,clues:[].freeze,wins:[].freeze,held:[].freeze,flown:false}.freeze
  STEPS=[:awaiting_den,:repelled,:returned,:hunt,:all].freeze

  def self.state(global)
    data=A.current_state(global)[STATE] || EMPTY
    unless data.is_a?(Hash) && data.keys.sort==[:clues,:flown,:held,:step,:wins] && STEPS.include?(data[:step]) &&
           [true,false].include?(data[:flown]) && [:clues,:wins,:held].all? { |k|
             key=k==:clues ? CLUES : HUNTS
             data[k].is_a?(Array) && data[k].uniq==data[k] && (data[k]-key).empty?
           } && (data[:held]-data[:wins]).empty?
      raise ArgumentError,"Invalid Mask Retrieval Squad state"
    end
    data
  end

  def self.ready?(global,bag)
    R.ready?(global,bag) && R.phase(global)==:hall
  end

  def self.place?(kind,map,event,id,hero)
    row=BLUE_PALDEA_KITAKAMI_MASKS[kind]
    return false unless row && map && hero
    mid,xy,name=row
    map.map_id==mid && [hero.x,hero.y]==xy && C::D::F.owner?(map,event,id,name)
  end

  def self.species(kind,profile)
    name,early,late=ROSTERS.fetch(kind)
    level,moves=(profile==:after ? late : early)
    [name,level,moves]
  end

  def self.mask_id(kind)
    stock=GameData::Item.try_get(STOCK.fetch(kind))
    return stock.id if stock
    key=FALLBACK.fetch(kind)
    native=GameData::Item.try_get(:TOWNMAP) || GameData::Item.try_get(:ROTOMCATALOG)
    return nil unless native && native.is_key_item?
    existing=GameData::Item.try_get(key)
    unless existing
      label={okidogi:"Máscara Angular",munkidori:"Máscara da Nascente",fezandipiti:"Máscara Ígnea"}.fetch(kind)
      GameData::Item.register(id:key,real_name:label,real_name_plural:label,price:0,pocket:native.pocket,
        consumable:false,show_quantity:false,real_description:"Máscara que pertence a Ogerpon.",
        flags:["KeyItem",OWNER])
      existing=GameData::Item.try_get(key)
    end
    existing && existing.is_key_item? && existing.flags.include?(OWNER) ? key : nil
  end

  def self.act(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:,item:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag)
    old=state(global)
    before=A.current_state(global)
    mutation=nil
    if kind==:ogerpon && old[:step]==:repelled
      return :missing unless bag.has?(R::RETURNED)
      mutation={step: :returned}
    elsif CLUES.include?(kind) && old[:step]==:returned && !old[:clues].include?(kind)
      mutation={clues:(old[:clues]+[kind]).freeze}
    elsif kind==:ogerpon && old[:step]==:returned
      return :need_clues unless (CLUES-old[:clues]).empty?
      mutation={step: :hunt}
    elsif kind==:flee && old[:step]==:hunt && !old[:flown]
      mutation={flown:true}
    elsif HUNTS.include?(kind) && old[:step]==:hunt && old[:wins].include?(kind) && !old[:held].include?(kind)
      held=(old[:held]+[kind]).freeze
      mutation={held:held}
      mutation[:step]=:all if (HUNTS-held).empty?
    end
    return :locked unless mutation
    return :declined unless present.call(kind,mutation)==true
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero) && before==A.current_state(global)
    if mutation[:held]
      id=item.call(kind)
      return :no_space unless id && (bag.has?(id) || bag.add(id))
    end
    took=mutation[:step]==:returned && kind==:ogerpon
    return :missing if took && !bag.remove(R::RETURNED)
    begin
      return mutation if C.commit_for(STATE,global,before,old.merge(mutation).freeze)
    rescue StandardError
      bag.add(R::RETURNED) if took
      raise
    end
    bag.add(R::RETURNED) if took
    :wrong_owner
  end

  def self.challenge(kind,global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag)
    old=state(global)
    valid=kind==:raid ? old[:step]==:awaiting_den :
          (HUNTS.include?(kind) && old[:step]==:hunt && !old[:wins].include?(kind) &&
            (kind!=:fezandipiti || old[:flown]))
    return :locked unless valid && player && player.party.any?(&:able?)
    return :busy if @active
    @active=true
    before=A.current_state(global)
    begin
      profile=C::D::G.base_ending?(global) ? :after : :before
      verdict=battle.call(kind,profile,species(kind,profile))
      return :unfinished unless [1,2].include?(verdict) && still_here.call && before==A.current_state(global)
      if verdict==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      updated=kind==:raid ? old.merge(step: :repelled) : old.merge(wins:(old[:wins]+[kind]).freeze)
      C.commit_for(STATE,global,before,updated.freeze) ? :won : :unfinished
    ensure
      @active=false
    end
  end

  def self.battle(origin,profile,foe)
    name,level,moves=foe
    C.wild_partnership(profile,name,level,:TOXICCHAIN,moves,gender:0,iv:nil,
      partner_battle:origin!=:raid,
      intro:origin==:raid ? "Munkidori protege a entrada da gruta!" : "Carmine: Vamos recuperar a máscara!")
  end

  def self.on_act(id,event,kind)
    ctx=C.live(id,event)
    if kind==:ogerpon && defined?(PaldeaKitakamiEnding) && state(ctx[:global])[:step]==:all
      return PaldeaKitakamiEnding.on_ogerpon(id,event)
    end
    if ([:raid]+HUNTS).include?(kind) && !state(ctx[:global])[:wins].include?(kind)
      result=challenge(kind,**ctx,player:$player,battle:method(:battle))
      return result unless result==:won
      if kind==:raid
        pbMessage("Munkidori foge com os outros dois. Ogerpon está dentro da gruta.")
        return result
      end
    end
    act(kind,**ctx,item:method(:mask_id),present:-> (key,change) {
      if change[:held]
        pbMessage("O Pokémon deixou a máscara de Ogerpon para trás.")
      elsif key==:flee
        pbMessage("Fezandipiti voa para o outro lado da trilha de Oni Mountain.")
      elsif key==:ogerpon && change[:step]==:returned
        pbMessage("Ogerpon aceita sua máscara. Carmine pede para descobrir onde os outros três Pokémon se esconderam.")
      elsif key==:ogerpon
        pbMessage("Carmine: Pelas pistas, procure a lagoa nos campos, o norte de Paradise Barrens e a trilha de Oni Mountain.")
      elsif key==:clue_water
        pbMessage("Morador: Vi Munkidori perto da lagoa de Wisteria.")
      elsif key==:clue_west
        pbMessage("Moradora: Okidogi foi para a parte mais seca de Paradise Barrens.")
      elsif key==:clue_peak
        pbMessage("Morador: Uma ave rondava o lado leste de Oni Mountain.")
      end
      true
    })
  end
end
