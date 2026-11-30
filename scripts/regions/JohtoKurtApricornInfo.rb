# J20 optional information, not a crafting system or change to Kurt's story.
# Deliberately unbound. A later reviewed existing local information event
# may call read; this file doesn't add/alter any event or reserve a MapID.
module BlueJohtoKurtApricornInfo
  def self.read(map_id, event_id, x, y, stand_x, stand_y)
    return false unless [map_id, event_id, x, y, stand_x, stand_y].all? { |v| v.is_a?(Integer) } &&
                        map_id > 0 && event_id > 0 && [x, y, stand_x, stand_y].all? { |v| v >= 0 } &&
                        (x - stand_x).abs + (y - stand_y).abs == 1 &&
                        defined?(BlueJohtoPilot) && defined?(BlueJohtoAzalea) &&
                        $game_map && $game_map.map_id == map_id &&
                        $game_player && $game_player.respond_to?(:pbFacingEvent)
    # BlueJohtoPilot.progress would initialize a hash. Read the existing
    # regional record instead and never call Kurt or claim_kurt_ball.
    state = BlueJohtoPilot.regional_state
    flags = state["johto_pilot"] if state
    return false unless flags.is_a?(Hash) && flags["slowpoke_well_cleared"] == true

    reader = $game_map.events[event_id]
    return false unless reader && reader.id == event_id && reader.x == x && reader.y == y &&
                        $game_player.x == stand_x && $game_player.y == stand_y &&
                        $game_player.pbFacingEvent(true).equal?(reader)
    # Authoritative installed source pattern for the original Kurt actor,
    # not a name, Kanto MapID, inferred house or new event.
    actors = $game_map.events.values.select { |actor| kurt_story_event?(actor) }
    return false unless actors.length == 1 && !actors[0].equal?(reader)
    return false unless native_item_types?

    pbMessage(_INTL("Em Azalea, Kurt fabrica Poké Bolas especiais usando Apricorns."))
    pbMessage(_INTL("A Fast Ball de agradecimento pelo resgate dos Slowpoke é separada de qualquer encomenda."))
    pbMessage(_INTL("Esta consulta apenas explica o trabalho de Kurt. Não aceita frutos nem encomendas."))
    true
  end

  def self.kurt_story_event?(actor)
    return false unless actor && actor.respond_to?(:list)
    commands = actor.list
    return false unless commands.is_a?(Array) && commands.length == 2 &&
                        commands[0] && commands[1]
    commands[0].code == 355 && commands[0].parameters == ["BlueJohtoAzalea.kurt"] &&
      commands[1].code == 0
  end

  def self.native_item_types?
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    apricorn = GameData::Item.try_get(:WHITEAPRICORN)
    gift = GameData::Item.try_get(:FASTBALL)
    apricorn && apricorn.respond_to?(:is_apricorn?) && apricorn.is_apricorn? &&
      gift && gift.respond_to?(:is_poke_ball?) && gift.is_poke_ball?
  end

  private_class_method :kurt_story_event?, :native_item_types?
end
