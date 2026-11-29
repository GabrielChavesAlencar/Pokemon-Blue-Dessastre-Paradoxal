# Cyllage bicycle/HM service and one native Strength side puzzle on Route 10.
# Source only: no global field hooks, map activation, or artificial badge.
module BlueKalosCyllageField
  REGION = "KALOS".freeze
  HM_CANDIDATES = [:HM04, :HMSTRENGTH].freeze
  BOULDER = 1001
  ORIGIN = [24, 12].freeze
  TARGET = [24, 11].freeze
  STAND = [24, 13].freeze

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
    item && item.respond_to?(:move) && item.move == :STRENGTH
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

  def self.can_push?(event)
    local = flags
    return false unless local && event && event.id == BOULDER && defined?(BlueRegions) &&
                        defined?($PokemonMap) && $PokemonMap
    return false if local["r10_boulder_moved"] == true
    return false unless [event.x, event.y] == ORIGIN &&
                        $game_player && [$game_player.x, $game_player.y] == STAND &&
                        $game_player.direction == 8
    item = HM_CANDIDATES.find { |id| id.to_s == local["cyllage_strength_hm"] && strength_item?(id) }
    unless item && $bag && $bag.has?(item) && route_open?
      pbMessage(_INTL("Faltam a Insígnia Penhasco e o HM de Strength recebido em Cyllage."))
      return false
    end
    state = BlueKalosOpening.regional_state
    return false unless BlueRegions.field_access(state, REGION, "STRENGTH", true) == :allowed
    unless $player && $player.party.any? { |pkmn| !pkmn.egg? && !pkmn.fainted? && pkmn.hasMove?(:STRENGTH) }
      pbMessage(_INTL("Um Pokémon apto da equipe precisa saber Strength."))
      return false
    end
    true
  end

  def self.confirm_push(event)
    local = flags
    return false unless local && event && event.id == BOULDER && [event.x, event.y] == TARGET
    local["r10_boulder_moved"] = true
    true
  end

  def self.side_reward
    local = flags
    return false unless local && route_open? && local["r10_boulder_moved"] == true
    return false if local["r10_tm73_received"] == true
    tm = GameData::Item.try_get(:TM73)
    return false unless tm && tm.respond_to?(:move) && tm.move == :THUNDERWAVE
    return false unless pbReceiveItem(:TM73)
    local["r10_tm73_received"] = true
    true
  end
end
