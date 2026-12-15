# Drayton's physical club tutorial and cafeteria enrolment, with separate Blueberry points.
module PaldeaBlueberryCampus
  P=PaldeaBlueberryPlazaStory
  A=P::A
  F=P::F
  STATE="paldea.story.indigo_disk.campus.v1".freeze
  STEPS=[:absent,:club,:donated,:member].freeze
  INITIAL={step: :absent,bp:0}.freeze

  def self.state(global)
    row=A.current_state(global)[STATE] || INITIAL
    raise ArgumentError,"Invalid Blueberry campus ledger" unless row.is_a?(Hash) &&
      row.keys.sort==[:bp,:step] && STEPS.include?(row[:step]) && row[:bp].is_a?(Integer) && row[:bp]>=0
    row
  end

  def self.place?(key,map,event,id,hero)
    spec=BLUE_PALDEA_BB_CAMPUS[key]
    return false unless spec && map && hero
    mid,xy,label=spec
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.open?(global,bag)
    P.ready?(global,bag) && P.won?(global) && A.current_state(global)[P::INVITE]==true
  end

  def self.perform(key,global:,map:,event:,id:,hero:,bag:,still_here:,confirm:)
    return :wrong_owner unless place?(key,map,event,id,hero) && still_here.call
    return :locked unless open?(global,bag)
    before=A.current_state(global)
    old=state(global)
    case key
    when :club_drayton
      return :already_done unless old[:step]==:absent
      row={step: :club,bp:old[:bp]+200}
    when :support_terminal
      return :already_done if [:donated,:member].include?(old[:step])
      return :locked unless old[:step]==:club
      return :insufficient if old[:bp]<150
      row={step: :donated,bp:old[:bp]-150}
    when :cafeteria_drayton
      return :already_done if old[:step]==:member
      return :locked unless old[:step]==:donated
      row={step: :member,bp:old[:bp]}
    else return :locked
    end
    return :declined unless confirm.call(key)==true
    return :wrong_owner unless still_here.call && place?(key,map,event,id,hero) && before==A.current_state(global)
    global.instance_variable_set(A::STORE,before.merge(STATE=>row.freeze).freeze)
    row[:step]
  end

  def self.room_available?(place,global,bag)
    return false unless open?(global,bag)
    case place
    when :club,:dorm then true
    when :cafeteria then [:donated,:member].include?(state(global)[:step])
    # The classroom scene belongs after the witnessed Blueberry Championship.
    else false
    end
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.escort?(id,event)
    here=$game_map
    ctx=P.live(id,event)
    res=P.invite(**ctx,present:-> {
      pbConfirmMessage("Drayton: Que tal conhecer a sala do Clube da Liga? Posso levar você.")
    })
    ready=ctx.fetch(:still_here).call && $game_map.equal?(here)
    ready && (res==:recorded || (res==:already_done && state($PokemonGlobal)[:step]==:absent))
  end

  def self.choose(id,event)
    @selected=nil
    ctx=live(id,event)
    return unless ctx[:still_here].call && place?(:deck,ctx[:map],event,id,ctx[:hero])
    places=[:club,:dorm,:cafeteria].select { |key| room_available?(key,ctx[:global],ctx[:bag]) }
    if places.empty?
      pbMessage("Recepção: Fale com a Carmine e o Drayton na Praça Central primeiro.")
      return
    end
    labels={club:"Clube da Liga",dorm:"Dormitório",cafeteria:"Cafeteria"}
    choice=pbMessage("Recepção: Qual sala você quer visitar?",places.map { |key| labels.fetch(key) }+["Cancelar"],places.length+1)
    @selected=places[choice] if ctx[:still_here].call && choice.is_a?(Integer) && choice>=0 && choice<places.length
  end

  def self.destination?(id,event,key)
    ctx=live(id,event)
    if @selected==key
      @selected=nil
      ctx[:still_here].call && place?(:deck,ctx[:map],event,id,ctx[:hero]) && room_available?(key,ctx[:global],ctx[:bag])
    else false
    end
  end

  def self.return?(id,event,key)
    ctx=live(id,event)
    [:club_exit,:dorm_exit,:cafeteria_exit,:class_exit].include?(key) && ctx[:still_here].call &&
      place?(key,ctx[:map],event,id,ctx[:hero])
  end

  def self.scene(id,event,key)
    if key==:cafeteria_kieran
      ctx=live(id,event)
      return :wrong_owner unless ctx[:still_here].call && place?(key,ctx[:map],event,id,ctx[:hero])
      return :locked unless room_available?(:cafeteria,ctx[:global],ctx[:bag])
      line=state(ctx[:global])[:step]==:member ? "Kieran: Vou te esperar como campeão." : "Kieran: O Drayton tem algo para dizer."
      pbMessage(line)
      return :spoke
    end
    result=perform(key,**live(id,event),confirm:-> (which) {
      case which
      when :club_drayton
        pbMessage("Drayton: A Liga usa Pontos Blueberry. Vou dar 200 BP para você conhecer o quadro de apoio do clube.")
        true
      when :support_terminal
        pbConfirmMessage("Apoiar o Clube de Beisebol com 150 BP?")
      when :cafeteria_drayton
        pbMessage("Drayton apresenta você aos líderes da Liga e ao campeão, Kieran. Seu cadastro de desafiante foi aprovado.")
        true
      else false
      end
    })
    pbMessage("Contribuição registrada. Drayton espera por você na cafeteria.") if result==:donated
    pbMessage("Veja o quadro de apoio do clube antes de falar com Drayton aqui.") if key==:cafeteria_drayton && result==:locked
    result
  end

  def self.rest(id,event)
    ctx=live(id,event)
    return false unless ctx[:still_here].call && place?(:bed,ctx[:map],event,id,ctx[:hero]) &&
                        room_available?(:dorm,ctx[:global],ctx[:bag]) && $player
    return false unless pbConfirmMessage("Descansar e recuperar sua equipe?") && ctx[:still_here].call
    $player.heal_party
    pbMessage("Sua equipe descansou.")
    true
  end
end
