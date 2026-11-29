# Authored J10 connection, independent of old preview-ready markers.
module BlueJohtoRoute36
  WATERING_CAN = :SQUIRTBOTTLE
  TREE = :SUDOWOODO

  def self.context(map_id)
    return nil unless defined?(BlueJohtoGoldenrod) && $game_map && $game_map.map_id == map_id
    flags = BlueJohtoGoldenrod.progress
    flags if flags && flags["ilex_passed"]
  end

  def self.water_can_available?
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    entry = GameData::Item.try_get(WATERING_CAN)
    entry && entry.respond_to?(:is_key_item?) && entry.is_key_item?
  end

  def self.florist(map_id)
    flags = context(map_id)
    return false unless flags && $bag && $bag.respond_to?(:has?)
    unless BlueJohtoGoldenrod.plain_earned?
      pbMessage(_INTL("Florista: Fale com Whitney até receber a Insígnia Plain e volte."))
      return false
    end
    if flags["goldenrod_squirtbottle_received"]
      pbMessage(_INTL("Florista: Leve o regador que entreguei até a árvore da Rota 36."))
      return false
    end
    unless water_can_available?
      pbMessage(_INTL("Florista: Ainda não recebemos o regador. Volte mais tarde."))
      return false
    end
    unless $bag.has?(WATERING_CAN) || (pbReceiveItem(WATERING_CAN) == true && $bag.has?(WATERING_CAN))
      pbMessage(_INTL("Florista: Abra espaço na Bolsa e volte para buscar o regador."))
      return false
    end
    flags["goldenrod_squirtbottle_received"] = true
    pbMessage(_INTL("Florista: Use o regador para observar de perto a árvore da Rota 36."))
    true
  end

  def self.forward(map_id, target, x, y, direction, require_tree)
    flags = context(map_id)
    return false unless flags
    if require_tree && !flags["route36_sudowoodo_cleared"]
      pbMessage(_INTL("Uma árvore estranha ainda bloqueia a trilha para a Rota 37."))
      return false
    end
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    return false unless [target, x, y, direction].all? { |v| v.is_a?(Integer) } &&
                        target != map_id && (1..999).cover?(target) && x >= 0 && y >= 0 &&
                        [2, 4, 6, 8].include?(direction)
    pbFadeOutIn { BlueRegionTravel.move_to([target, x, y, direction]) }
    $game_map && $game_map.map_id == target
  end

  def self.hide(map_id, event_id)
    return false unless $game_map && $game_map.map_id == map_id && $game_self_switches
    evt = $game_map.events[event_id]
    return false unless evt && evt.name == "JH_S36_SUDOWOODO"
    $game_self_switches[[map_id, event_id, "A"]] = true
    evt.refresh
    true
  end

  def self.tree(map_id, event_id)
    flags = context(map_id)
    return false unless flags && $game_self_switches && $game_map.events[event_id] &&
                        $game_map.events[event_id].name == "JH_S36_SUDOWOODO"
    return hide(map_id, event_id) if flags["route36_sudowoodo_cleared"]
    unless BlueJohtoGoldenrod.plain_earned? && flags["goldenrod_squirtbottle_received"] &&
           water_can_available? && $bag && $bag.has?(WATERING_CAN)
      pbMessage(_INTL("A árvore se mexe. Depois de receber a Insígnia Plain, leve o regador da florista."))
      return false
    end
    unless defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
           defined?(GameData::Species) && GameData::Species.respond_to?(:exists?) &&
           GameData::Species.exists?(TREE) && $player &&
           $player.party.any? { |pkmn| pkmn && pkmn.respond_to?(:able?) && pkmn.able? }
      pbMessage(_INTL("Volte com um Pokémon pronto para a batalha."))
      return false
    end
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Regar a árvore estranha?"))

    # start_core returns the native outcome, not the truthy result of
    # WildBattle.start (which can also return true when the player flees).
    outcome = WildBattle.start_core(TREE, 20)
    case outcome
    when 1, 4
      flags["route36_sudowoodo_cleared"] = true
      flags["route36_sudowoodo_result"] = (outcome == 4 ? "caught" : "defeated")
      hide(map_id, event_id)
      pbMessage(_INTL("A trilha para a Rota 37 ficou livre."))
      true
    when 3
      pbMessage(_INTL("Sudowoodo voltou a se fingir de árvore. Você pode tentar novamente."))
      false
    else
      false
    end
  end
end
