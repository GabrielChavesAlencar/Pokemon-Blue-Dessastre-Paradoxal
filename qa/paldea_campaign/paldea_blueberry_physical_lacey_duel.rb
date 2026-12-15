# Owns no fees, battle money or TM state. It only routes the existing court NPC.
module PaldeaBlueberryPhysicalLaceyDuel
  C=PaldeaBlueberryCampus
  Q=PaldeaBlueberryLaceyTrial
  E=PaldeaBlueberryEliteLeague

  def self.dispatch(ctx,player:,quiz:,duel:,media_ready:)
    return :wrong_owner unless Q.valid_scene?(:lacey,ctx)
    global,bag=ctx.values_at(:global,:bag)
    return quiz.call unless Q.cleared?(global,bag)
    # The League adapter can finish a pending TM claim after a prior win even
    # if the current party is not battle-ready or tracks were later moved.
    return duel.call if E.state(global)[:won].include?(:lacey)
    return :need_two unless player && player.party.count(&:able?)>=2
    return :media_sealed unless media_ready.call==true
    duel.call
  end

  def self.media_armed?
    media=defined?(BLUE_PALDEA_BB_BATTLE_MEDIA) && BLUE_PALDEA_BB_BATTLE_MEDIA[:lacey]
    !!(media && media[:trainer]=="PALDEA_QA_BB_LACEY_ELITE")
  end

  def self.event(id,event)
    ctx=C.live(id,event)
    result=dispatch(ctx,player:$player,quiz:-> {PaldeaBlueberryCoastalCourt.lacey(id,event)},
        duel:-> {E.event(id,event,:lacey)},media_ready:method(:media_armed?))
    pbMessage("Lacey: Você precisa de dois Pokémon prontos para esta batalha em duplas.") if result==:need_two
    pbMessage("O desafio está concluído. A batalha ainda aguarda os recursos originais.") if result==:media_sealed
    result
  end
end
