# Teal Mask finale. Four successive real RGSS battles follow the original mask order.
# The cross-DLC completion bit is awarded only after capture, the final Carmine duel and the farewell.
module PaldeaKitakamiEnding
  M=PaldeaKitakamiMasks
  A=M::A
  C=M::C
  S=C::D::S
  KEY="paldea.story.teal_mask.finale.v1".freeze
  CREDIT=PaldeaExpansionGate::TEAL_MASK_ENDING
  EMPTY={step: :awaiting_mossui,mask:0,personal_id:nil}.freeze
  STEPS=[:awaiting_mossui,:apology,:duel,:ogerpon,:caught,:farewell,:ended].freeze
  ORDER=[
    [2,:MOLDBREAKER,:HEARTHFLAMEMASK,"Ígnea"].freeze,
    [1,:WATERABSORB,:WELLSPRINGMASK,"da Nascente"].freeze,
    [3,:STURDY,:CORNERSTONEMASK,"Angular"].freeze,
    [0,:DEFIANT,nil,"Verde"].freeze,
  ].freeze
  OGERPON={before:[20,[:IVYCUDGEL,:SLAM,:GROWTH,:VINEWHIP].freeze].freeze,
           after:[70,[:IVYCUDGEL,:LOWKICK,:SLAM,:GRASSYTERRAIN].freeze].freeze}.freeze
  DUELS={
    kieran:{
      before:[
        [:SHIFTRY,33,:CHLOROPHYLL,[:BULLETSEED,:FAKEOUT,:PAYBACK,:AERIALACE].freeze,nil].freeze,
        [:YANMEGA,37,:TINTEDLENS,[:AIRCUTTER,:QUICKATTACK,:ANCIENTPOWER,:BUGBUZZ].freeze,nil].freeze,
        [:DIPPLIN,36,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DOUBLEHIT,:DRAGONBREATH,:DEFENSECURL].freeze,nil].freeze,
        [:PROBOPASS,33,:STURDY,[:POWERGEM,:ROCKTOMB,:ROCKBLAST,:SPARK].freeze,nil].freeze,
        [:POLIWRATH,38,:WATERABSORB,[:BRICKBREAK,:BELLYDRUM,:LIQUIDATION,:ICEPUNCH].freeze,nil].freeze,
        [:GLISCOR,37,:HYPERCUTTER,[:AERIALACE,:BULLDOZE,:POISONTAIL,:HARDEN].freeze,nil].freeze,
      ].freeze,
      after:[
        [:SHIFTRY,71,:WINDRIDER,[:FAKEOUT,:TAILWIND,:LEAFBLADE,:DARKPULSE].freeze,:FOCUSSASH].freeze,
        [:YANMEGA,72,:TINTEDLENS,[:BUGBUZZ,:AIRSLASH,:ANCIENTPOWER,:PSYCHIC].freeze,:KEEBERRY].freeze,
        [:DIPPLIN,72,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DOUBLEHIT,:DRAGONPULSE,:ENERGYBALL].freeze,:LEFTOVERS].freeze,
        [:PROBOPASS,71,:STURDY,[:POWERGEM,:BODYPRESS,:ZAPCANNON,:FLASHCANNON].freeze,:PETAYABERRY].freeze,
        [:POLIWRATH,72,:WATERABSORB,[:CLOSECOMBAT,:BELLYDRUM,:LIQUIDATION,:ICEPUNCH].freeze,:SITRUSBERRY].freeze,
        [:GLISCOR,76,:HYPERCUTTER,[:EARTHQUAKE,:ROCKTOMB,:DUALWINGBEAT,:XSCISSOR].freeze,:YACHEBERRY].freeze,
      ].freeze,
    }.freeze,
    carmine:{
      before:[
        [:MIGHTYENA,33,:INTIMIDATE,[:CRUNCH,:HOWL,:TAKEDOWN,:FIREFANG].freeze,nil].freeze,
        [:MORPEKO,33,:HUNGERSWITCH,[:AURAWHEEL,:SEEDBOMB,:TORMENT,:UPROAR].freeze,nil].freeze,
        [:LEAVANNY,34,:SWARM,[:XSCISSOR,:SLASH,:STRINGSHOT,:TRAILBLAZE].freeze,nil].freeze,
        [:NINETALES,34,:FLASHFIRE,[:INCINERATE,:SPITE,:EXTRASENSORY,:WILLOWISP].freeze,nil].freeze,
        [:SINISTCHA,35,:HOSPITALITY,[:MATCHAGOTCHA,:FOULPLAY,:SCALD,:STUNSPORE].freeze,nil].freeze,
      ].freeze,
      after:[
        [:MIGHTYENA,70,:INTIMIDATE,[:CRUNCH,:HOWL,:SUCKERPUNCH,:PLAYROUGH].freeze,nil].freeze,
        [:MORPEKO,71,:HUNGERSWITCH,[:AURAWHEEL,:LASHOUT,:THUNDERWAVE,:SEEDBOMB].freeze,:FOCUSSASH].freeze,
        [:LEAVANNY,72,:CHLOROPHYLL,[:LEAFBLADE,:XSCISSOR,:SWORDSDANCE,:FELLSTINGER].freeze,nil].freeze,
        [:NINETALES,72,:FLASHFIRE,[:FLAMETHROWER,:EXTRASENSORY,:WILLOWISP,:DISABLE].freeze,nil].freeze,
        [:SINISTCHA,74,:HOSPITALITY,[:MATCHAGOTCHA,:HEX,:STUNSPORE,:SCALD].freeze,:OCCABERRY].freeze,
      ].freeze,
    }.freeze,
  }.freeze
  CASH={kieran:{before:1672,after:5776}.freeze,carmine:{before:1960,after:4144}.freeze}.freeze
  @active=false

  def self.state(global)
    data=A.current_state(global)[KEY] || EMPTY
    valid=data.is_a?(Hash) && data.keys.sort==[:mask,:personal_id,:step] && STEPS.include?(data[:step]) &&
          (0..4).include?(data[:mask]) && (data[:personal_id].nil? || data[:personal_id].is_a?(Integer))
    raise ArgumentError,"Invalid Teal Mask ending checkpoint" unless valid
    data
  end

  def self.place?(kind,map,event,id,hero)
    return M.place?(:ogerpon,map,event,id,hero) if kind==:ogerpon
    return S::S.owner?(map,event,id,hero) if kind==:farewell
    row=BLUE_PALDEA_KITAKAMI_ENDING[kind]
    return false unless row && map && hero
    n,xy,label=row
    map.map_id==n && [hero.x,hero.y]==xy && C::D::F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    M.ready?(global,bag) && M.state(global)[:step]==:all
  end

  def self.progress(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag)
    prior=A.current_state(global)
    old=state(global)
    if kind==:apology && old[:step]==:awaiting_mossui
      return :declined unless present.call(kind)==true
      return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
      return C.commit_for(KEY,global,prior,old.merge(step: :apology).freeze) ? :apology : :unfinished
    elsif kind==:farewell && old[:step]==:farewell && old[:personal_id].is_a?(Integer) && old[:mask]==4
      return :declined unless present.call(kind)==true
      return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero) && A.current_state(global)==prior
      global.instance_variable_set(A::STORE,prior.merge(KEY=>old.merge(step: :ended).freeze,CREDIT=>true).freeze)
      return :ended
    end
    :locked
  end

  def self.duel(kind,global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:)
    return :wrong_owner unless still_here.call && place?(kind,map,event,id,hero)
    return :locked unless ready?(global,bag) && player && player.party.any?(&:able?)
    return :busy if @active
    old=state(global)
    next_step=({kieran: :duel,carmine: :farewell})[kind]
    return :locked unless next_step && old[:step]==({kieran: :apology,carmine: :caught})[kind]
    return :locked if kind==:carmine && old[:personal_id].nil?
    @active=true
    before=A.current_state(global)
    begin
      profile=C::D::G.base_ending?(global) ? :after : :before
      money=player.money
      outcome=battle.call(kind,profile,DUELS.fetch(kind).fetch(profile))
      return :unfinished unless [1,2].include?(outcome) && still_here.call && A.current_state(global)==before
      if outcome==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      begin
        player.money=money+CASH.fetch(kind).fetch(profile)
        return next_step if C.commit_for(KEY,global,before,old.merge(step:next_step).freeze)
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

  def self.ogerpon(global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:,present:,capture:)
    return :wrong_owner unless still_here.call && place?(:ogerpon,map,event,id,hero)
    return :locked unless ready?(global,bag) && player
    return :busy if @active
    old=state(global)
    return :locked unless [:duel,:ogerpon].include?(old[:step])
    profile=C::D::G.base_ending?(global) ? :after : :before
    @active=true
    begin
      while old[:mask]<ORDER.length
        return :need_party unless player.party.any?(&:able?)
        before=A.current_state(global)
        outcome=battle.call(profile,ORDER.fetch(old[:mask]))
        return :unfinished unless [1,2].include?(outcome) && still_here.call && place?(:ogerpon,map,event,id,hero) &&
                                  A.current_state(global)==before
        if outcome==2
          player.heal_party if player.party.none?(&:able?)
          return :lost
        end
        old=old.merge(step: :ogerpon,mask:old[:mask]+1).freeze
        return :unfinished unless C.commit_for(KEY,global,before,old)
      end
      before=A.current_state(global)
      return :declined unless present.call==true
      return :wrong_owner unless still_here.call && place?(:ogerpon,map,event,id,hero) && A.current_state(global)==before
      captured=capture.call(profile)
      return :no_space unless captured.is_a?(Integer)
      return :unfinished unless still_here.call && place?(:ogerpon,map,event,id,hero) && state(global)==old
      a_current=A.current_state(global)
      C.commit_for(KEY,global,a_current,old.merge(step: :caught,personal_id:captured).freeze) ? :caught : :unfinished
    ensure
      @active=false
    end
  end

  def self.battle_mask(profile,data)
    form,ability,item,label=data
    level,moves=OGERPON.fetch(profile)
    return nil unless Battle.method_defined?(:pbCanTerastallize?) && defined?(GameData::Type)
    C.wild_partnership(profile,:OGERPON,level,ability,moves,gender:1,iv:nil,item:item,form:form,
      partner_battle:false,force_wild_tera:true,intro:"Ogerpon ergue a Máscara #{label}.")
  end

  def self.capture(profile)
    return nil if pbBoxesFull?
    level,moves=OGERPON.fetch(profile)
    mon=C.make_mon(:OGERPON,level,:DEFIANT,moves,nil,1,form:0)
    return nil unless mon && pbAddPokemon(mon)
    mon.personalID
  end

  def self.on_ogerpon(id,event)
    outcome=ogerpon(**C.live(id,event),player:$player,battle:method(:battle_mask),capture:method(:capture),
      present:-> {pbConfirmMessage("Ogerpon quer seguir viagem com você. Aceitar?")})
    pbMessage("Kieran aceita a escolha de Ogerpon. Carmine espera na Praça da Lealdade.") if outcome==:caught
    outcome
  end

  def self.on_actor(id,event,kind)
    ctx=C.live(id,event)
    if [:apology,:farewell].include?(kind)
      return progress(kind,**ctx,present:-> (step) {
        if step==:apology
          pbMessage("Moradora: Kieran nos contou a verdade. Ogerpon, sentimos muito pelo que aconteceu.")
          pbMessage("Carmine: Vamos levar Ogerpon de volta à gruta.")
        else
          pbMessage("Briar: O trabalho de campo acabou. Nosso grupo volta à Academia Blueberry.")
          pbMessage("A aventura da Máscara Verde em Kitakami chegou ao fim.")
        end
        true
      })
    end
    duel(kind,**ctx,player:$player,battle:-> (who,profile,roster) {
      if who==:kieran
        S.trainer_battle(profile,roster,version:4,prompt:"Kieran: Ainda quero batalhar antes que Ogerpon decida com quem viajar.")
      else
        PaldeaMossuiRuntime.battle(profile,roster,version:2,prompt:"Carmine: Vamos batalhar mais uma vez, para guardar uma boa lembrança da viagem.")
      end
    })
  end
end
