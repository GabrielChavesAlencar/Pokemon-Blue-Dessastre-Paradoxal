# Never joins the wings or opens the main route past the eastern frontier.
module BlueKalosLostHotel
  READY_FILE = "Data/blue-kalos-lost-hotel-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LOST_HOTEL_V1_READY".freeze
  MAP_R16 = 5125
  BOULDER = 3601
  BOULDER_NAME = "HOTEL_R16_BOULDER".freeze
  ORIGIN = [25, 10].freeze
  TARGET = [25, 9].freeze
  STAND = [25, 11].freeze
  TRAINERS = {
    # Map IDs are the existing Lab reservations, not new allocations.
    rui: [:BLUE_KALOS_HOTEL_PUNK_M, "Rui", :north, 5094, 3601, "HOTEL_PUNK_RUI", 7, 10].freeze,
    lia: [:BLUE_KALOS_HOTEL_PUNK_F, "Lia", :north, 5094, 3602, "HOTEL_PUNK_LIA", 18, 7].freeze,
    teo: [:BLUE_KALOS_HOTEL_PUNK_M, "Teo", :south, 5095, 3601, "HOTEL_PUNK_TEO", 8, 9].freeze
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosAutumnRoutes)
    BlueKalosAutumnRoutes.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.hotel_open?
    !!(flags && ready? && BlueKalosAutumnRoutes.open?)
  end

  def self.south_open?
    local = flags
    !!(local && hotel_open? && local["kalos_hotel_r16_boulder_moved"] == true)
  end

  def self.hotel_blocked
    return unless flags
    pbMessage(_INTL("O acesso ao hotel está interditado. Confirme que a fábrica retomou a produção."))
  end

  def self.south_blocked
    return hotel_blocked unless hotel_open?
    pbMessage(_INTL("Desobstrua a escada: use Strength na pedra ao lado do corredor."))
  end

  def self.north_post
    return unless flags
    pbMessage(_INTL("Hotel Perdido, ala norte. A volta é por esta mesma escada da Rota 15."))
  end

  def self.south_post
    return unless flags
    pbMessage(_INTL("Hotel Perdido, ala sul. Desloque a pedra para liberar a escada da Rota 16."))
  end

  def self.north_wall
    return unless flags
    pbMessage(_INTL("As salas mais profundas estão isoladas pelo desabamento."))
  end

  def self.boulder_context?(local, map, actor, player, native, event, position)
    return false unless local && flags.equal?(local) && hotel_open? &&
                        local["kalos_hotel_r16_boulder_moved"] != true &&
                        map && $game_map.equal?(map) && map.map_id == MAP_R16 &&
                        actor && $game_player.equal?(actor) && player && $player.equal?(player) &&
                        native && $PokemonMap.equal?(native) &&
                        event && event.id == BOULDER && event.name == BOULDER_NAME &&
                        event.map_id == MAP_R16 && [event.x, event.y] == position
    events = map.events
    events.is_a?(Hash) && events[BOULDER].equal?(event)
  end

  def self.can_push?(local, map, actor, player, native, event)
    return false unless boulder_context?(local, map, actor, player, native, event, ORIGIN) &&
                        [actor.x, actor.y] == STAND && actor.direction == 8 &&
                        actor.pbFacingEvent(true).equal?(event) &&
                        defined?(BlueKalosCyllageField) && defined?(BlueRegions)
    item = BlueKalosCyllageField::HM_CANDIDATES.find do |id|
      id.to_s == local["cyllage_strength_hm"] && BlueKalosCyllageField.strength_item?(id)
    end
    state = BlueKalosOpening.regional_state
    !!(item && $bag && $bag.has?(item) && BlueKalosCyllageField.route_open? && state &&
       BlueRegions.field_access(state, "KALOS", "STRENGTH", true) == :allowed &&
       player.party.any? { |mon| !mon.egg? && !mon.fainted? && mon.hasMove?(:STRENGTH) })
  end

  # The authored event owns a single attempt. A coordinate on a different
  # event/map or a later standalone callback never certifies movement.
  def self.push(event, strength, move_boulder)
    return false if @pushing
    local, map, actor, player, native = flags, $game_map, $game_player, $player, $PokemonMap
    context = [local, map, actor, player, native, event]
    unless can_push?(*context)
      if boulder_context?(*context, ORIGIN) && [actor.x, actor.y] == STAND && actor.direction == 8
        pbMessage(_INTL("Traga o HM de Strength de Cyllage, a Insígnia Penhasco e um Pokémon apto que saiba o golpe."))
      end
      return false
    end
    return false unless strength.respond_to?(:call) && move_boulder.respond_to?(:call)
    @pushing = true
    begin
      unless native.strengthUsed
        return false unless strength.call
      end
      return false unless can_push?(*context) && native.strengthUsed
      move_boulder.call
      return false unless boulder_context?(*context, TARGET)
      local["kalos_hotel_r16_boulder_moved"] = true
      true
    ensure
      @pushing = false
    end
  end

  private_class_method :boulder_context?, :can_push?

  def self.battle_contact?(key, local, map, actor, player, event)
    info = TRAINERS[key]
    return false unless info && local && flags.equal?(local) && hotel_open? &&
                        map && $game_map.equal?(map) && actor && $game_player.equal?(actor) &&
                        player && $player.equal?(player) && event
    _, _, wing, id, slot, name, x, y = info
    return false unless (wing != :south || south_open?) && map.map_id == id &&
                        map.respond_to?(:events) && actor.respond_to?(:pbFacingEvent)
    rows = map.events
    return false unless rows.is_a?(Hash) && rows[slot].equal?(event) && event.id == slot &&
                        event.map_id == id && event.name == name && [event.x, event.y] == [x, y] &&
                        actor.pbFacingEvent(true).equal?(event)
    dx, dy = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[actor.direction]
    dx && [actor.x + dx, actor.y + dy] == [x, y]
  end

  def self.battle(key)
    return false if @battling
    local, map, actor, player = flags, $game_map, $game_player, $player
    info = TRAINERS[key]
    return false unless info && map && map.respond_to?(:events) && map.events.is_a?(Hash)
    event = map.events[info[4]]
    context = [key, local, map, actor, player, event]
    return false unless battle_contact?(*context)
    kind, name, = info
    receipt = "kalos_hotel_" + key.to_s + "_won"
    return false if local[receipt] == true
    @battling = true
    begin
      return false unless BlueKalosLaverreGym.native_win?(kind, name) &&
                          battle_contact?(*context) && local[receipt] != true
      local[receipt] = true
      true
    ensure
      @battling = false
    end
  end

  private_class_method :battle_contact?

  FLING_MAP = 5095
  FLING_EVENT = 3602
  FLING_NAME = "HOTEL_FLING".freeze
  FLING_TILE = [16, 4].freeze
  FLING_RECEIPT = "kalos_hotel_tm56_received".freeze

  def self.fling_contact?(local, map, actor, player, bag, event)
    return false unless local.is_a?(Hash) && flags.equal?(local) && south_open? &&
                        map && $game_map.equal?(map) && map.map_id == FLING_MAP &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player) && bag && $bag.equal?(bag) && event
    rows = map.events
    return false unless rows.is_a?(Hash) && rows[FLING_EVENT].equal?(event) &&
                        event.id == FLING_EVENT && event.map_id == FLING_MAP &&
                        event.name == FLING_NAME && [event.x, event.y] == FLING_TILE &&
                        actor.pbFacingEvent(true).equal?(event)
    dx, dy = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[actor.direction]
    dx && [actor.x + dx, actor.y + dy] == FLING_TILE
  end
  private_class_method :fling_contact?

  def self.fling(event)
    return false if @receiving_fling
    local, map, actor, player, bag = flags, $game_map, $game_player, $player, $bag
    ctx = [local, map, actor, player, bag, event]
    return false unless fling_contact?(*ctx) && local[FLING_RECEIPT] != true
    item = GameData::Item.try_get(:TM56)
    return false unless item && item.id == :TM56 && item.is_machine? && item.move == :FLING
    @receiving_fling = true
    begin
      return false unless fling_contact?(*ctx) && local[FLING_RECEIPT] != true
      # Stock pbReceiveItem opens a modal before adding to the global bag.
      # Commit the one stock machine to the bound bag/profile first, then notify.
      unless bag.add(:TM56, 1)
        pbMessage(_INTL("Abra espaço na mochila e volte para buscar a MT."))
        return false
      end
      local[FLING_RECEIPT] = true
      pbMessage(_INTL("Você recebeu a MT56: Fling!"))
      true
    ensure
      @receiving_fling = false
    end
  end
end
