# Only two local cab stops, tied to the same verified native grid state as walking.
module BlueKalosLumioseNorth
  READY_FILE = "Data/blue-kalos-lumiose-north-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LUMIOSE_NORTH_V1_READY".freeze
  FARE = 710
  MAPID_LAB_LINES = {
    north: [5099, 5097, 21, 27].freeze, south: [5097, 5099, 21, 1].freeze
  }.freeze
  MAPID_LAB_STOPS = {
    north: [2801, "KALOS_LUMIOSE_SOUTH_CAB", 23, 9].freeze,
    south: [2801, "KALOS_LUMIOSE_NORTH_CAB", 16, 15].freeze
  }.freeze

  def self.state
    return nil unless defined?(BlueKalosOpening)
    BlueKalosOpening.regional_state
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.north_open?
    !!(state && ready? && defined?(BlueKalosPowerGenerator) && BlueKalosPowerGenerator.power_online?)
  end

  def self.blackout
    return unless state
    pbMessage(_INTL("A Avenida Norte está interditada enquanto a usina estiver sem transmissão."))
  end

  def self.road_sign
    return unless state
    return blackout unless north_open?
    pbMessage(_INTL("A energia voltou. A Avenida Norte de Lumiose está aberta ao sul."))
  end

  def self.boulevard
    return unless state
    pbMessage(_INTL("Avenida Norte. A Rota 13 fica a noroeste. A Avenida Sul é acessível a pé, sem tarifa."))
  end

  def self.heal
    return false unless state && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Enfermeira: Quer descansar seus Pokémon?"))
    $player.heal_party
    pbMessage(_INTL("Sua equipe foi recuperada."))
    true
  end

  def self.line(direction)
    return nil unless [:north, :south].include?(direction) && defined?(BlueKalosLumioseCabBindings::LINES)
    route = BlueKalosLumioseCabBindings::LINES[direction]
    return nil unless route.is_a?(Array) && route.length == 4 &&
                      route.all? { |value| value.is_a?(Integer) }
    from, to, x, y = route
    legacy = from.between?(1, 999) && to.between?(1, 999) && from != to && x >= 0 && y >= 0
    return route if legacy || route == MAPID_LAB_LINES[direction]
    nil
  end

  def self.cab_contact?(direction, route, map, actor)
    return false unless map && actor && $game_map.equal?(map) && $game_player.equal?(actor)
    return true if route[0].between?(1, 999)
    return false unless route == MAPID_LAB_LINES[direction] && map.respond_to?(:events) &&
                        actor.respond_to?(:pbFacingEvent)
    events = map.events
    id, name, x, y = MAPID_LAB_STOPS[direction]
    event = events[id] if events.is_a?(Hash)
    !!(event && event.id == id && event.name == name && event.map_id == map.map_id &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.trip_ready?(local, player, temp, scene, origin)
    state.equal?(local) && north_open? && $player.equal?(player) &&
      $game_temp.equal?(temp) && $scene.equal?(scene) && $game_map.map_id == origin &&
      $game_player && $game_player.can_map_transfer_with_follower? &&
      !temp.player_transferring
  end

  def self.taxi(direction)
    local = state
    return false unless local
    unless north_open?
      pbMessage(_INTL("Táxi: Estamos sem serviço até a usina restabelecer a energia."))
      return false
    end
    route = line(direction)
    return false unless route && defined?($player) && $player && $game_temp &&
                        $scene.is_a?(Scene_Map) && $game_map.map_id == route[0]
    player, temp, scene, map, actor = $player, $game_temp, $scene, $game_map, $game_player
    route = route.dup
    from, to, x, y = route
    return false unless trip_ready?(local, player, temp, scene, from) && cab_contact?(direction, route, map, actor)
    label = direction == :north ? _INTL("Avenida Norte") : _INTL("Avenida Sul")
    return false unless pbConfirmMessage(_INTL("Táxi para {1} por {2} Pokédolares?", label, FARE))
    # No confirmation, changed power, changed map or inadequate money means no fee.
    return false unless trip_ready?(local, player, temp, scene, from) && line(direction) == route &&
                        cab_contact?(direction, route, map, actor)
    if player.money < FARE
      pbMessage(_INTL("Táxi: Você não tem o valor da corrida. Use a avenida a pé."))
      return false
    end
    charged = false
    arrived = false
    pbFadeOutIn do
      next unless trip_ready?(local, player, temp, scene, from) && player.money >= FARE &&
                  line(direction) == route && cab_contact?(direction, route, map, actor)
      previous = [temp.player_new_map_id, temp.player_new_x, temp.player_new_y, temp.player_new_direction]
      begin
        player.money -= FARE
        charged = true
        # The same live grid predicate is checked again before touching transfer fields.
        next unless trip_ready?(local, player, temp, scene, from) && line(direction) == route &&
                    cab_contact?(direction, route, map, actor)
        temp.player_new_map_id = to
        temp.player_new_x = x
        temp.player_new_y = y
        temp.player_new_direction = 2
        scene.transfer_player
        arrived = $game_map.map_id == to && [$game_player.x, $game_player.y] == [x, y]
      ensure
        unless arrived
          temp.player_new_map_id, temp.player_new_x, temp.player_new_y, temp.player_new_direction = previous
          player.money += FARE if charged
        end
      end
    end
    arrived
  end
end
