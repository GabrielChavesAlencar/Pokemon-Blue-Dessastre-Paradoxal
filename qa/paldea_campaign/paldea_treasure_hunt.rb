# Story opening only: the announcement and the three invitations are separate.
module PaldeaTreasureHunt
  T=PaldeaAcademyTravel
  O=T::O
  A=O::A
  F=O::F
  CITY=8002
  STATE="paldea_treasure_briefing".freeze
  YARD="Paldea: Clavell announces the Treasure Hunt [QA]".freeze
  EXIT="Paldea: return from the Academy schoolyard [QA]".freeze
  OUTSIDE=["Paldea: Nemona at the start of the Treasure Hunt [QA]",
           "Paldea: Arven at the start of the Treasure Hunt [QA]"].freeze
  ARCS=[:victory_road,:path_of_legends,:starfall_street].freeze
  STAGES=[:announcement,:invitations].freeze

  def self.stage(global)
    a=A.current_state(global)[STATE]
    raise ArgumentError,"Invalid Treasure Hunt state" unless a.nil? || STAGES.include?(a)
    a
  end

  def self.announced?(global)
    O.rested?(global) && STAGES.include?(stage(global))
  end

  def self.briefed?(global)
    announced?(global) && stage(global)==:invitations
  end

  def self.record(global:,map:,event:,id:,kind:,present:)
    labels=kind==:announcement ? [YARD] : (kind==:invitations ? OUTSIDE : [])
    return :wrong_owner unless map && map.map_id==CITY && labels.any? { |label| F.owner?(map,event,id,label) }
    return :rest_required unless O.rested?(global)
    prior=A.current_state(global)
    now=stage(global)
    case kind
    when :announcement
      return :already_seen if now
    when :invitations
      return :announcement_required if now.nil?
      return :already_seen if now==kind
    end
    return :busy if @running
    @running=true
    begin
      edition=O::H.edition(global)
      return :missing_edition unless edition
      return :postponed unless present.call(kind,edition)==true && A.current_state(global)==prior
      global.instance_variable_set(A::STORE,prior.merge(STATE=>kind).freeze)
      :recorded
    ensure
      @running=false
    end
  end

  def self.pick_room_or_yard(global:,map:,event:,id:,player:,pick:)
    return nil unless map && map.map_id==T::MAP && F.owner?(map,event,id,T::DESK) && T.at?(player,T::FRONT)
    options=T.options(global)
    if O.rested?(global)
      options=options+[:schoolyard]
    end
    return nil if options.empty?
    labels=options.map { |k| k==:schoolyard ? "Pátio da Academia" : T::NAMES.fetch(k) }
    pos=pick.call(labels+["Voltar"])
    return nil unless pos.is_a?(Integer) && pos>=0 && pos<options.length
    choice=options[pos]
    if choice==:schoolyard
      O.rested?(global) ? choice : nil
    else
      O.eligible?(global,choice) ? choice : nil
    end
  end

  def self.exit?(map,event,id,player)
    map && map.map_id==CITY && F.owner?(map,event,id,EXIT) && T.at?(player,[59,27])
  end

  def self.on_choose(id,event)
    pick_room_or_yard(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player,
      pick:->(choices) { pbMessage("Selecione um destino da Academia.",choices,choices.length) })
  end

  def self.on_exit?(id,event,to_steps)
    exit?($game_map,event,id,$game_player) && announced?($PokemonGlobal)==to_steps
  end

  def self.present(kind,edition)
    partner=edition=="Naranja" ? "Koraidon" : "Miraidon"
    if kind==:announcement
      pbMessage("Clavell: Começa hoje o projeto de campo da Academia #{edition}: a Caça ao Tesouro!")
      pbMessage("Clavell: Viajem por Paldea e descubram o que é valioso para vocês. Não entrem na Grande Cratera.")
    else
      pbMessage("Nemona: Na Rota da Vitória, desafie os oito ginásios e depois tente alcançar o nível de Campeão.")
      pbMessage("Arven: No Caminho das Lendas, procure comigo os cinco Titãs e as Herba Mystica.")
      pbMessage("Cassiopeia liga: Na Operação Starfall, ajude a desmantelar as cinco bases da Equipe Star.")
      pbMessage("Arven: E quando encontrarmos as ervas, vou fazer um sanduíche que até #{partner} vai querer provar.")
    end
    true
  end

  def self.on_scene(id,event,kind)
    result=record(global:$PokemonGlobal,map:$game_map,event:event,id:id,kind:kind,present:method(:present))
    case result
    when :rest_required then pbMessage("A atividade começa depois de descansar no dormitório.")
    when :announcement_required then pbMessage("Clavell espera os alunos no pátio. Use o terminal do saguão.")
    else nil
    end
  end
end
