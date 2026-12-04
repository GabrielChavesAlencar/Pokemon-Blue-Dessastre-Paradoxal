# Goldenrod + the previous lobby only; no uniform, battle, tower upper access,
# Ilex, forced moves, or unrelated event swaps are part of this slice.
module BlueJohtoRadioOccupation
  CITY = 604
  ENTRY = "goldenrod_radio_lobby_entered_authored_v1".freeze
  CLEARED = "goldenrod_radio_tower_cleared".freeze
  PREFIX = "JH_J15_RADIO_OCCUPATION_".freeze
  PRIOR_PREFIX = "JH_GOLDENROD_RADIO_".freeze
  CITY_EVENTS = %w[LOOKOUT PATROL].freeze
  LOBBY_EVENTS = %w[QUIZ TERMINAL RULES UPPER_GUARD].freeze

  def self.point?(point, size)
    point.is_a?(Array) && point.size == size && point.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.register(lobby, city_door, lobby_landing, city_events, lobby_events)
    return false unless lobby.is_a?(Integer) && (1..999).cover?(lobby) && !(600..699).cover?(lobby)
    return false unless point?(city_door, 2) && point?(lobby_landing, 3) && [2, 4, 6, 8].include?(lobby_landing.last)
    return false unless city_events.is_a?(Hash) && lobby_events.is_a?(Hash) &&
                        city_events.keys.sort == CITY_EVENTS.sort && lobby_events.keys.sort == LOBBY_EVENTS.sort
    return false unless [city_events, lobby_events].all? { |table|
      table.values.uniq.size == table.size && table.values.all? { |id| id.is_a?(Integer) && id.positive? }
    }
    return false unless defined?(BlueJohtoElmRelay) && defined?(pbRgssExists?) &&
                        [CITY, lobby].all? { |mid| pbRgssExists?(format("Data/Map%03d.rxdata", mid)) } &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    proposal = [lobby, city_door.dup.freeze, lobby_landing.dup.freeze,
                city_events.dup.freeze, lobby_events.dup.freeze].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_enter_map, :blue_johto_radio_door_entry, proc { |old| note_entry(old) })
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_radio_occupation,
                      proc { |scene, changed| reconcile(scene, changed) })
    true
  end

  def self.flags
    return nil unless @binding && defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
    local = BlueJohtoPilot.progress
    local if local.is_a?(Hash)
  end

  def self.active?
    local = flags
    !!(local && local["ilex_passed"] == true && [nil, false].include?(local[CLEARED]) &&
       BlueJohtoElmRelay.handoff_delivered?)
  end

  def self.native_lobby_entered?
    local = flags
    !!(active? && local && local[ENTRY] == true)
  end

  def self.note_entry(old)
    @entry_from = nil
    return unless @binding && active? && old == CITY && $game_map && $game_map.map_id == @binding[0] &&
                  $game_temp && $game_player && [$game_player.x, $game_player.y] == @binding[1]
    local = flags
    requested = [$game_temp.player_new_map_id, $game_temp.player_new_x,
                 $game_temp.player_new_y, $game_temp.player_new_direction]
    if local && requested.all? { |value| value.is_a?(Integer) } &&
       requested == [@binding[0], *@binding[2]]
      @entry_from = [requested.freeze, local, $game_player].freeze
    end
  end

  def self.confirm_entry(scene, changed)
    claim, @entry_from = @entry_from, nil
    return false unless claim && changed == true && defined?(Scene_Map) && scene.is_a?(Scene_Map) &&
                        active? && $game_player && $game_map && $game_map.map_id == @binding[0]
    expected, original_flags, original_actor = claim
    return false unless $game_player.equal?(original_actor)
    position = [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction]
    return false unless position.all? { |value| value.is_a?(Integer) } && position == expected
    local = flags
    return false unless local.equal?(original_flags) && !local.frozen? &&
                        [nil, false, true].include?(local[ENTRY])
    local[ENTRY] = true
    true
  end

  def self.event_name(key)
    %w[QUIZ TERMINAL RULES].include?(key) ? PRIOR_PREFIX + key : PREFIX + key
  end

  def self.reconcile(scene = nil, changed = false)
    confirm_entry(scene, changed)
    return false unless @binding && $game_map && $game_self_switches
    map = $game_map.map_id
    events = map == CITY ? @binding[3] : (map == @binding[0] ? @binding[4] : nil)
    return false unless events && flags
    active = active?
    # Read and repair only the temporary event pages in this blueprint.
    events.each do |name, id|
      actor = $game_map.events[id]
      next unless actor && actor.respond_to?(:name) && actor.name == event_name(name)
      key = [map, id, "A"]
      next if !!$game_self_switches[key] == active
      $game_self_switches[key] = active
      actor.refresh if actor.respond_to?(:refresh)
    end
    true
  end

  def self.talk(map, topic)
    return false unless @binding && active? && topic.is_a?(Symbol) && $game_map && $game_map.map_id == map
    name = topic.to_s
    events = map == CITY ? @binding[3] : (map == @binding[0] ? @binding[4] : nil)
    id = events && events[name]
    actor = id && $game_map.events[id]
    return false unless actor && actor.respond_to?(:name) && actor.name == event_name(name) &&
                        $game_self_switches && $game_self_switches[[map, id, "A"]] == true
    case topic
    when :LOOKOUT
      pbMessage(_INTL("Rocket: A Torre de Rádio está sob nosso controle. A rua continua aberta."))
    when :PATROL
      pbMessage(_INTL("Rocket: Quem quiser sair de Goldenrod, que saia. Não atrapalhe a transmissão."))
    when :QUIZ
      pbMessage(_INTL("Recepção: O quiz está suspenso enquanto os Rockets ocupam a torre."))
    when :TERMINAL
      pbMessage(_INTL("Terminal: A programação normal foi interrompida."))
    when :RULES
      pbMessage(_INTL("Aviso temporário: a saída para Goldenrod continua aberta."))
    when :UPPER_GUARD
      pbMessage(_INTL("Rocket: Só o pessoal autorizado pode passar para os andares de cima."))
    else
      return false
    end
    true
  end
end
