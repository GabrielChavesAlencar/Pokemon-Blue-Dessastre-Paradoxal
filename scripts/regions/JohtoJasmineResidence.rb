# The durable Amphy cure is the only authority. Switch A in each owned
# actor is a repairable local presentation cache, never a story prerequisite.
module BlueJohtoJasmineResidence
  CITY = 606

  def self.register(lantern_map, lantern_jasmine, gym_map, gym_jasmine, gym_landing)
    return false unless [lantern_map, gym_map].all? { |m| m.is_a?(Integer) && (1..999).cover?(m) } &&
                        lantern_map != gym_map && ![lantern_map, gym_map].include?(CITY)
    return false unless [lantern_jasmine, gym_jasmine].all? { |i| i.is_a?(Integer) && i.positive? }
    return false unless gym_landing.is_a?(Array) && gym_landing.length == 2 &&
                        gym_landing.all? { |i| i.is_a?(Integer) && i >= 0 }
    return false unless defined?(BlueJohtoAmphyCure) && defined?(pbRgssExists?) &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    return false unless [CITY, lantern_map, gym_map].all? { |m| pbRgssExists?(format("Data/Map%03d.rxdata", m)) }
    binding = [lantern_map, lantern_jasmine, gym_map, gym_jasmine, gym_landing.dup.freeze].freeze
    return @binding == binding if @binding
    @binding = binding
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_jasmine_residence_refresh,
                      proc { |_scene, _changed| reconcile_display })
    EventHandlers.add(:on_step_taken, :blue_johto_jasmine_residence_step,
                      proc { |actor| reconcile_display if actor && actor.equal?($game_player) })
    true
  end

  def self.local?
    @binding && defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state && $game_map
  end

  def self.reconcile_display(before_entry = false)
    return false unless @binding && $game_map && $game_self_switches
    lmap, levent, gmap, gevent = @binding
    current = $game_map.map_id
    return false unless current == lmap || current == gmap || (before_entry && current == CITY)
    return false unless local?
    cured = BlueJohtoAmphyCure.healed?
    [[lmap, levent], [gmap, gevent]].each do |map, event|
      key = [map, event, "A"]
      next if !!$game_self_switches[key] == cured
      $game_self_switches[key] = cured
      if current == map && $game_map.respond_to?(:events)
        actor = $game_map.events[event]
        actor.refresh if actor && actor.respond_to?(:refresh)
      end
    end
    true
  rescue StandardError
    false
  end

  def self.enter(city, room, x, y)
    return false unless local? && city == CITY && $game_map.map_id == CITY &&
                        room == @binding[2] && [x, y] == @binding[4]
    unless BlueJohtoAmphyCure.healed?
      pbMessage(_INTL("Fechado: Jasmine está no Farol cuidando de Amphy."))
      return false
    end
    return false unless reconcile_display(true) && defined?(BlueRegionTravel) &&
                        BlueRegionTravel.respond_to?(:move_to)
    pbFadeOutIn { BlueRegionTravel.move_to([room, x, y, 8]) }
    !!($game_map && $game_map.map_id == room)
  end

  def self.guide(room)
    return false unless local? && room == @binding[2] && $game_map.map_id == room
    if BlueJohtoAmphyCure.healed?
      pbMessage(_INTL("Guia: Amphy já está bem. Jasmine voltou para cuidar do ginásio."))
    else
      pbMessage(_INTL("O atendimento do ginásio está suspenso. A saída para Olivine fica ao sul."))
    end
    true
  end

  # Battle callbacks need the exact installed actor, not only an open door.
  def self.gym_actor_present?(room, event_id)
    return false unless local? && room == @binding[2] && event_id == @binding[3] &&
                        $game_map.map_id == room && BlueJohtoAmphyCure.healed? &&
                        $game_self_switches && $game_self_switches[[room, event_id, "A"]] == true
    actor = $game_map.events[event_id]
    actor && actor.respond_to?(:name) && actor.name == "JH_J13_JASMINE_RESIDENCE_LEADER" &&
      actor.respond_to?(:character_name) && !actor.character_name.to_s.empty?
  end

  def self.welcome(room)
    return false unless local? && room == @binding[2] && $game_map.map_id == room &&
                        BlueJohtoAmphyCure.healed?
    pbMessage(_INTL("Jasmine: Obrigada por ajudar Amphy. Já voltei ao ginásio, e ela está bem no Farol."))
    true
  end
end
