# Local script callbacks. They do not register hooks, grant a global item,
# or open the unfinished western half of Route 7.
module BlueKalosCamphrier
  CUT_HMS = [:HM01, :HMCUT].freeze
  CUT_RECEIPT = "parfum_cut_hm".freeze

  def self.cut_hm?(id)
    return false unless defined?(GameData::Item)
    item = GameData::Item.try_get(id)
    !!(item && item.respond_to?(:is_HM?) && item.is_HM? &&
       item.respond_to?(:move) && item.move == :CUT)
  end

  def self.cut_context?(local, map, actor, bag)
    return false unless local && flags.equal?(local) && r06_open? &&
                        local["viola_defeated"] == true && !local.key?(CUT_RECEIPT) &&
                        map && $game_map.equal?(map) && actor && $game_player.equal?(actor) &&
                        bag && $bag.equal?(bag) && defined?(BlueRegions) &&
                        BlueRegions.known?("KALOS")
    state = BlueKalosOpening.regional_state
    return false unless state && BlueRegions.local_achievements(state, "KALOS").include?("BUG")
    events = map.events if map.respond_to?(:events)
    return false unless events.is_a?(Hash)
    post = events[402]
    !!(post && post.id == 402 && post.map_id == map.map_id &&
       post.name == "KALOS_SHAUNA_WEST" && [post.x, post.y] == [7, 14] &&
       actor.pbFacingEvent(true).equal?(post))
  end

  def self.garden_cut_choice(local)
    map, actor, bag = $game_map, $game_player, $bag
    return :shauna unless cut_context?(local, map, actor, bag)
    supported = CUT_HMS.select { |id| cut_hm?(id) }
    return :shauna if supported.empty?
    @cut_dialog = true
    begin
      options = [_INTL("Examinar o achado junto às sebes")]
      options.push(_INTL("Falar com Shauna")) unless local["furfrou_found"] == true
      options.push(_INTL("Voltar"))
      choice = pbMessage(_INTL("Jardim oeste do Palácio Parfum."), options, -1)
      if choice == 1 && options.length == 3
        return cut_context?(local, map, actor, bag) ? :shauna : false
      end
      return false unless choice == 0 && cut_context?(local, map, actor, bag)
      owned = supported.find { |id| cut_hm?(id) && bag.has?(id) }
      hm = owned || supported.find { |id| cut_hm?(id) }
      return false unless hm
      unless owned || pbReceiveItem(hm)
        pbMessage(_INTL("O achado continua no jardim. Abra espaço na Bolsa e volte."))
        return false
      end
      return false unless cut_context?(local, map, actor, bag) &&
                          cut_hm?(hm) && bag.has?(hm)
      local[CUT_RECEIPT] = hm.to_s
      pbMessage(_INTL("A MO de Cut foi registrada em Kalos. Ensine o golpe a um Pokémon compatível."))
      true
    ensure
      @cut_dialog = false
    end
  end

  def self.flags
    return nil unless defined?(BlueKalosOpening) && defined?(BlueKalosPostViola) &&
                      BlueKalosPostViola.r04_open?
    BlueKalosOpening.flags
  end

  def self.r05_open?
    local = flags
    !!(local && local["sycamore_won"] == true &&
      %w[BULBASAUR CHARMANDER SQUIRTLE].include?(local["sycamore_partner"]))
  end

  def self.r05_blocked
    return unless flags
    pbMessage(_INTL("Visite o laboratório de Sycamore e escolha o seu parceiro antes de sair para Camphrier."))
  end

  def self.find_castle
    return unless r05_open?
    pbMessage(_INTL("O Castelo Shabboneau fica atrás das muralhas, no lado norte da vila."))
  end

  # Camphrier's town guide is also #401. Only the actual castle page can
  # record the briefing that the Route 6 branch reads.
  KEEPER_CONTACT = [5139, 401, "KALOS_SHABBONEAU_KEEPER", 9, 4].freeze

  def self.keeper_contact
    local, map, actor, player = flags, $game_map, $game_player, $player
    return nil unless local && r05_open? && map && map.respond_to?(:map_id) &&
                      map.respond_to?(:events) && actor && actor.respond_to?(:pbFacingEvent) && player
    high_id, number, name, x, y = KEEPER_CONTACT
    id = map.map_id
    return nil unless id.is_a?(Integer) && (id.between?(1, 999) || id == high_id)
    events = map.events
    return nil unless events.is_a?(Hash)
    event = events[number]
    return nil unless event && event.id == number && event.map_id == id && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list) && event.list.is_a?(Array)
    ops = event.list.map { |command| [command.code, command.parameters] }
    return nil unless ops == [[355, ["BlueKalosCamphrier.keeper"]], [0, []]]
    [BlueKalosOpening.regional_state, local, map, actor, player, event]
  end

  def self.keeper
    return false if @briefing
    contact = keeper_contact
    return false unless contact
    local = contact[1]
    @briefing = true
    begin
      if local["palace_flute_loan"] == true
        pbMessage(_INTL("Guardião: Você encontrou a Flauta Poké. Guarde-a para quando a ponte puder ser reaberta."))
      else
        pbMessage(_INTL("Guardião: A flauta que acorda Snorlax está no Palácio Parfum. Pegue o desvio pela Rota 6."))
        current = keeper_contact
        return false unless current && current.zip(contact).all? { |now, first| now.equal?(first) }
        local["shabboneau_briefed"] = true
      end
      true
    ensure
      @briefing = false
    end
  end

  def self.r06_open?
    local = flags
    !!(local && r05_open? && local["shabboneau_briefed"] == true)
  end

  def self.r06_blocked
    return unless flags
    pbMessage(_INTL("Converse com o guardião no Castelo Shabboneau antes de visitar o Palácio Parfum."))
  end

  def self.bridge_sign
    return unless r05_open?
    pbMessage(_INTL("A ponte está fechada. Volte para Camphrier ou siga pelo desvio do palácio."))
  end

  def self.shauna(post)
    return false if @cut_dialog
    local = flags
    return false unless local && r06_open? && [:west, :east].include?(post)
    if post == :west
      chosen = garden_cut_choice(local)
      return chosen unless chosen == :shauna
    end
    return false if local["furfrou_found"] == true
    side = post.to_s
    if local["furfrou_stage"] == "north"
      hint = _INTL("Shauna: Ele foi para a passagem norte! Deixe-me no posto leste e aproxime-se pelo oeste.")
    else
      hint = _INTL("Shauna: Deixe-me no posto oeste e aproxime-se das pegadas pelo leste.")
    end
    # Menu callbacks may yield. A reply from an old region/map/position or
    # a different puzzle step must not write into the original save record.
    map, actor = $game_map, $game_player
    origin = [actor.x, actor.y] if actor && actor.respond_to?(:x) && actor.respond_to?(:y)
    progress = [local["furfrou_stage"], local["furfrou_post"]]
    return false unless pbConfirmMessage(_INTL("{1}\nPedir para Shauna guardar este posto?", hint))
    return false unless flags.equal?(local) && r06_open? && $game_map.equal?(map) &&
                        $game_player.equal?(actor) &&
                        (!origin || [actor.x, actor.y] == origin) &&
                        local["furfrou_found"] != true &&
                        progress == [local["furfrou_stage"], local["furfrou_post"]]
    local["furfrou_post"] = side
    local["furfrou_stage"] = "middle" unless local["furfrou_stage"] == "north"
    pbMessage(_INTL("Shauna: Vou ficar aqui. Vá pela outra passagem."))
    true
  end

  def self.tracks(side)
    local = flags
    return false unless local && r06_open? && [:west, :east].include?(side)
    if local["furfrou_found"] == true
      pbMessage(_INTL("As pegadas terminam aqui. Furfrou voltou para casa."))
      return false
    end
    case [local["furfrou_stage"], local["furfrou_post"], side]
    when ["middle", "west", :east]
      local["furfrou_stage"] = "north"
      local.delete("furfrou_post")
      pbMessage(_INTL("Furfrou correu para a passagem norte. Combine com Shauna um novo posto."))
    when ["north", "east", :west]
      local["furfrou_found"] = true
      local.delete("furfrou_stage")
      local.delete("furfrou_post")
      pbMessage(_INTL("As duas saídas estão fechadas. Shauna alcançou Furfrou! Fale com o mordomo perto da entrada."))
    else
      pbMessage(_INTL("Furfrou ainda tem uma passagem livre. Fale com Shauna em um dos dois postos."))
      return false
    end
    true
  end

  def self.butler
    local = flags
    return false unless local && r06_open?
    if local["palace_flute_loan"] == true
      pbMessage(_INTL("Mordomo: A flauta está emprestada para o guardião de Shabboneau."))
      return false
    elsif local["furfrou_found"] != true
      pbMessage(_INTL("Mordomo: Ajude Shauna a encontrar Furfrou no labirinto do jardim."))
      return false
    end
    # Story-owned receipt, not a global Bag item or proof of the bridge
    # encounter. Record it before the message yields so retry is idempotent.
    local["palace_flute_loan"] = true
    pbMessage(_INTL("Mordomo: Obrigado por encontrar Furfrou. Empresto a Flauta Poké ao guardião de Shabboneau."))
    true
  end
end
