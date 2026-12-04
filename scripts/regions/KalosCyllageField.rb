# Cyllage bicycle/HM service and one native Strength side puzzle on Route 10.
# Source only: no global field hooks, map activation, or artificial badge.
module BlueKalosCyllageField
  REGION = "KALOS".freeze
  HM_CANDIDATES = [:HM04, :HMSTRENGTH].freeze
  BOULDER = 1001
  ORIGIN = [24, 12].freeze
  TARGET = [24, 11].freeze
  STAND = [24, 13].freeze
  SIDE_REWARD_EVENT = [1002, "KALOS_R10_THUNDERWAVE", 28, 11].freeze

  def self.flags
    return nil unless defined?(BlueKalosCyllage) && BlueKalosCyllage.coast_open?
    BlueKalosCyllage.flags
  end

  def self.route_open?
    local = flags
    state = BlueKalosOpening.regional_state if local
    !!(state && defined?(BlueRegions) && state["achievements"].is_a?(Hash) &&
      state["achievements"][REGION].is_a?(Array) &&
      BlueRegions.local_achievements(state, REGION).include?("CLIFF"))
  end

  def self.route_blocked
    return unless flags
    pbMessage(_INTL("A saída norte de Cyllage abre depois que você vencer Grant."))
  end

  def self.r10_sign
    return unless route_open?
    pbMessage(_INTL("Os menires cercam a trilha. Uma passagem lateral usa Strength. Volte ao sul para Cyllage."))
  end

  def self.cycle_shop
    local = flags
    return false unless local && defined?($bag) && $bag && GameData::Item.try_get(:BICYCLE)
    if local["cyllage_bicycle_color"]
      pbMessage(_INTL("Aproveite sua bicicleta nos caminhos externos!"))
      return false
    end
    answer = pbMessage(_INTL("As bicicletas são feitas em mais de uma cor?"),
                       [_INTL("Sim"), _INTL("Não"), _INTL("Voltar")], -1)
    return false unless answer == 0
    colors = [_INTL("Verde"), _INTL("Amarela"), _INTL("Voltar")]
    selected = pbMessage(_INTL("Qual cor você prefere?"), colors, -1)
    return false unless selected.is_a?(Integer) && selected.between?(0, 1)
    return false unless flags.equal?(local) && !local.key?("cyllage_bicycle_color")
    unless $bag.has?(:BICYCLE) || pbReceiveItem(:BICYCLE)
      pbMessage(_INTL("Abra espaço na Bolsa e volte para buscar sua bicicleta."))
      return false
    end
    # The native item controls bike mounting. The color is a local shop
    # receipt, not a claim that separate riding sprites are installed.
    local["cyllage_bicycle_color"] = %w[green yellow].fetch(selected)
    pbMessage(_INTL("Preferência anotada. Esta edição usa o visual padrão da bicicleta."))
    true
  end

  def self.strength_item?(id)
    item = GameData::Item.try_get(id)
    item && item.id == id && item.respond_to?(:is_HM?) && item.is_HM? && item.move == :STRENGTH
  end

  def self.hm_guide
    local = flags
    return false unless local && defined?($bag) && $bag
    acquired = HM_CANDIDATES.find { |id| id.to_s == local["cyllage_strength_hm"] }
    if acquired && strength_item?(acquired) && $bag.has?(acquired)
      pbMessage(_INTL("Grant: Com a Insígnia Penhasco e um Pokémon que saiba Strength, você pode empurrar pedras."))
      return false
    end
    hm = HM_CANDIDATES.find { |id| strength_item?(id) && $bag.has?(id) } ||
         HM_CANDIDATES.find { |id| strength_item?(id) }
    return false unless hm
    pbMessage(_INTL("Grant: Leve o HM de Strength. Para usá-lo fora da batalha, conquiste a Insígnia Penhasco."))
    return false unless $bag.has?(hm) || pbReceiveItem(hm)
    local["cyllage_strength_hm"] = hm.to_s
    true
  end

  def self.boulder_event?(event, map)
    return false unless event && map && $game_map.equal?(map) && map.respond_to?(:events)
    events = map.events
    !!(events.is_a?(Hash) && events[BOULDER].equal?(event) && event.id == BOULDER &&
       event.name == "KALOS_R10_STRENGTH_BOULDER" && event.map_id == map.map_id)
  end

  def self.can_push?(event, show_message = true)
    local, map, actor, metadata = flags, $game_map, $game_player, $PokemonMap
    return false unless local && actor && metadata && metadata.respond_to?(:strengthUsed) &&
                        metadata.respond_to?(:movedEvents) && boulder_event?(event, map)
    # The native boulder resets on map re-entry; the reward receipt doesn't.
    # Physical position, not the historical receipt, decides another push.
    return false unless [event.x, event.y] == ORIGIN && [actor.x, actor.y] == STAND &&
                        actor.direction == 8 && actor.pbFacingEvent(true).equal?(event)
    item = HM_CANDIDATES.find { |id| id.to_s == local["cyllage_strength_hm"] && strength_item?(id) }
    unless item && $bag && $bag.has?(item) && route_open?
      pbMessage(_INTL("Faltam a Insígnia Penhasco e o HM de Strength recebido em Cyllage.")) if show_message
      return false
    end
    state = BlueKalosOpening.regional_state
    return false unless BlueRegions.field_access(state, REGION, "STRENGTH", true) == :allowed
    unless $player && $player.party.any? { |pkmn| pkmn && !pkmn.egg? && !pkmn.fainted? && pkmn.hasMove?(:STRENGTH) }
      pbMessage(_INTL("Um Pokémon apto da equipe precisa saber Strength.")) if show_message
      return false
    end
    true
  end

  def self.prepare_push(event)
    return nil unless can_push?(event)
    [flags, $game_map, $game_player, event, $PokemonMap, $bag, $player].freeze
  end

  def self.push_context?(event, prepared)
    return false unless prepared.is_a?(Array) && prepared.length == 7
    local, map, actor, physical_event, metadata, bag, player = prepared
    local && flags.equal?(local) && route_open? && $game_player.equal?(actor) &&
      $PokemonMap.equal?(metadata) && $bag.equal?(bag) && $player.equal?(player) &&
      metadata.strengthUsed == true && event.equal?(physical_event) && boulder_event?(event, map) &&
      [actor.x, actor.y, actor.direction] == [STAND[0], STAND[1], 8]
  end

  def self.authorized_push?(event, prepared)
    push_context?(event, prepared) && can_push?(event, false)
  end

  def self.confirm_push(event, prepared = nil)
    return false unless push_context?(event, prepared) && [event.x, event.y] == TARGET
    local, map, _, _, metadata = prepared
    moved = metadata.movedEvents
    entry = moved[[map.map_id, BOULDER]] if moved.is_a?(Hash)
    return false unless entry.is_a?(Array) && entry.first(2) == TARGET
    local["r10_boulder_moved"] = true
    true
  end

  def self.side_reward_contact?(map, actor)
    return false unless map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = SIDE_REWARD_EVENT
    event = events[id]
    !!(event && event.id == id && event.name == name && event.map_id == map.map_id &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.side_reward
    return false if @side_reward_active
    local, map, actor, bag = flags, $game_map, $game_player, $bag
    return false unless local && route_open? && local["r10_boulder_moved"] == true
    return false if local.key?("r10_tm73_received")
    return false unless bag && bag.respond_to?(:quantity) && side_reward_contact?(map, actor)
    tm = GameData::Item.try_get(:TM73)
    return false unless tm && tm.respond_to?(:move) && tm.move == :THUNDERWAVE
    @side_reward_active = true
    begin
      before = bag.quantity(:TM73)
      return false unless pbReceiveItem(:TM73) && bag.quantity(:TM73) == before + 1
      local["r10_tm73_received"] = true
      true
    ensure
      @side_reward_active = false
    end
  end
end
