# Court-facing native traversal, not a transfer or a new ride ability.
module PaldeaBlueberryCoastalCourt
  P=PaldeaBlueberryCampus
  F=P::F
  Q=PaldeaBlueberryLaceyTrial
  MAP=8083
  TILE=384
  CLIFF=[14,20].freeze
  NORTH=[14,19].freeze
  SOUTH=[14,21].freeze
  FACINGS={NORTH=>2,SOUTH=>8}.freeze
  CARDS=[
    ["Onde Pikachu acumula a eletricidade?",[["Cauda",:tail],["Bochechas",:cheeks],["Orelhas",:ears]]],
    ["Que parte de Venonat funciona como radar?",[["Antenas",:antennae],["Patas",:feet],["Olhos",:eyes]]],
    ["Qual Sinistea tem o selo da Forma Autêntica?",
      [["Esquerda",:left],["Direita",:right],["A do meio",:signed_cup]]],
    ["Onde ficou o Minior rosa que apareceu primeiro?",[["À esquerda",:left],["No meio",:center],["À direita",:pink_minior]]],
    ["Em que parte do Granbull Lacey apoia a cabeça?",[["Na barriga",:belly],["Na pata",:paw],["No focinho",:snout]]],
  ].map { |q,l| [q.freeze,l.map(&:freeze).freeze].freeze }.freeze

  def self.destination(map,event,id,hero,global:,bag:,earned:,free:)
    return nil unless map && hero && map.map_id==MAP && earned && free &&
                      Q.member?(global,bag) && defined?(BLUE_PALDEA_COASTAL_CLIFF)
    from=[hero.x,hero.y]
    return nil unless FACINGS[from]==hero.direction && F.owner?(map,event,id,BLUE_PALDEA_COASTAL_CLIFF)
    to=from==NORTH ? SOUTH : NORTH
    return nil unless map.valid?(*to) && map.data[CLIFF[0],CLIFF[1],0]==TILE &&
                      map.data[to[0],to[1],0]==385 &&
                      map.events.values.none? { |other| other.at_coordinate?(*to) }
    to
  end

  def self.climb(id,event)
    map=$game_map
    hero=$game_player
    return false unless map && hero && $game_temp && $PokemonGlobal && $bag
    earned=defined?(PaldeaLegendsTrail) && PaldeaLegendsTrail.titan_receipt?($PokemonGlobal,:dragon)
    free=!$PokemonGlobal.surfing && !$PokemonGlobal.bicycle &&
          !$game_temp.in_battle && !$game_temp.player_transferring &&
          !hero.moving? && !hero.jumping?
    target=destination(map,event,id,hero,global:$PokemonGlobal,bag:$bag,earned:earned,free:free)
    return false unless target
    return false unless hero.jumpForward(2)
    $game_map.equal?(map) && [hero.x,hero.y]==target
  end

  def self.reception(id,event)
    result=Q.enrol(P.live(id,event),confirm:-> {pbConfirmMessage("Inscrição no desafio da Lacey por 50 BP?")})
    pbMessage("Inscrição confirmada. Lacey está na quadra.") if result==:paid || result==:already_paid
    pbMessage("A inscrição custa 50 BP.") if result==:insufficient
    result
  end

  def self.pick(question)
    prompt,choices=CARDS.fetch(question)
    if question==2
      pbMessage("Observe a base das três xícaras: lisa • com uma marca • lisa.")
    elsif question==3
      pbMessage("Os Minior aparecem nesta ordem: rosa, azul e verde.")
      pbMessage("Eles se cruzam! Agora você enxerga azul, verde e rosa.")
    end
    selected=pbMessage(prompt,choices.map(&:first)+["Cancelar"],choices.length+1)
    return nil unless selected.is_a?(Integer) && selected>=0 && selected<choices.length
    choices[selected][1]
  end

  def self.lacey(id,event)
    ctx=P.live(id,event)
    return :wrong_owner unless Q.valid_scene?(:lacey,ctx)
    if Q.cleared?($PokemonGlobal,$bag)
      pbMessage("Lacey: Você acertou todas. Vamos guardar a batalha da Liga para a próxima etapa.")
      return :battle_sealed
    end
    loop do
      result=Q.answer(ctx,given:method(:pick))
      next if result==:next
      pbMessage("Lacey: Pode tentar esta pergunta mais uma vez.") if result==:incorrect
      pbMessage("Desafio concluído. A batalha da Liga ainda não está disponível nesta versão.") if result==:cleared
      return result
    end
  end
end
