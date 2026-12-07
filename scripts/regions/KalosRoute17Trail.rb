# Scope: the Route 17 foot approach, not a Mamoswine mount.
module BlueKalosRoute17Trail
  READY_FILE = "Data/blue-kalos-route17-approach-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_ROUTE17_APPROACH_V1_READY".freeze
  RIDGE_MAP_ID = 5127
  RIDGE_FIND = [3902, "R17_RIDGELINE_FIND".freeze, 8, 4].freeze
  RIDGE_RECEIPT = "r17_ridge_rare_candy".freeze
  RIDGE_PENDING = "native_delivery_pending".freeze

  def self.flags
    return nil unless defined?(BlueKalosFrostCavern)
    BlueKalosFrostCavern.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.open?
    !!(flags && ready? && BlueKalosFrostCavern.crisis_resolved?)
  end

  def self.blocked
    return unless flags
    if ready?
      pbMessage(_INTL("A estrada de montanha só reabre após o resgate do Abomasnow na Caverna do Gelo."))
    else
      pbMessage(_INTL("A passagem para a Rota 17 ainda está fechada."))
    end
  end

  def self.east_post
    return unless flags
    return blocked unless open?
    pbMessage(_INTL("O posto e a trilha baixa da Rota 17 estão abertos. A travessia da neve profunda segue interditada."))
  end

  def self.station
    return unless flags
    pbMessage(_INTL("Posto de montanha. Siga a pé até a trilha baixa; a praça de Dendemille fica a oeste."))
  end

  def self.ridge
    return unless flags
    pbMessage(_INTL("Daqui se vê o campo de neve. Nenhuma trilha o cruza a pé."))
  end

  def self.snowbank
    return unless flags
    pbMessage(_INTL("A neve acumulada fecha a passagem. Volte pelo posto ao oeste."))
  end

  def self.ridge_event(local, map, actor, player)
    return nil unless local && flags.equal?(local) && open? &&
                      map && $game_map.equal?(map) && map.map_id == RIDGE_MAP_ID &&
                      map.respond_to?(:events) && actor && $game_player.equal?(actor) &&
                      actor.respond_to?(:pbFacingEvent) && player && $player.equal?(player)
    events = map.events
    return nil unless events.is_a?(Hash)
    id, name, x, y = RIDGE_FIND
    event = events[id]
    return nil unless event && event.id == id && event.name == name &&
                      event.map_id == RIDGE_MAP_ID && [event.x, event.y] == [x, y] &&
                      actor.pbFacingEvent(true).equal?(event)
    event
  end

  def self.ridge_contact?(local, map, actor)
    !!ridge_event(local, map, actor, $player)
  end

  def self.rare_candy
    return false if @ridge_claim_active
    local, map, actor, player, bag = flags, $game_map, $game_player, $player, $bag
    event = ridge_event(local, map, actor, player)
    return false unless event && bag && bag.respond_to?(:quantity)
    if local.key?(RIDGE_RECEIPT)
      if local[RIDGE_RECEIPT] == RIDGE_PENDING
        pbMessage(_INTL("A entrega anterior precisa ser conferida antes de outra tentativa."))
      end
      return false
    end
    return false unless defined?(GameData::Item)
    item = GameData::Item.try_get(:RARECANDY)
    return false unless item && item.respond_to?(:id) && item.id == :RARECANDY
    before = bag.quantity(:RARECANDY)
    return false unless before.is_a?(Integer) && before >= 0 &&
                        ridge_event(local, map, actor, player).equal?(event) &&
                        $bag.equal?(bag) && !local.key?(RIDGE_RECEIPT)
    @ridge_claim_active = true
    local[RIDGE_RECEIPT] = RIDGE_PENDING
    begin
      received = pbReceiveItem(:RARECANDY)
      after = bag.quantity(:RARECANDY)
      return false unless local[RIDGE_RECEIPT].equal?(RIDGE_PENDING)
      if received == false && after == before && $bag.equal?(bag) &&
         ridge_event(local, map, actor, player).equal?(event)
        # Ordinary bag-full/cancel: no delivered item and unchanged context.
        local.delete(RIDGE_RECEIPT)
        return false
      end
      return false unless received == true && after == before + 1 &&
                          ridge_event(local, map, actor, player).equal?(event) && $bag.equal?(bag)
      local[RIDGE_RECEIPT] = true
      true
    ensure
      # Uncertain results leave a review hold instead of offering a second item.
      @ridge_claim_active = false
    end
  end
end
