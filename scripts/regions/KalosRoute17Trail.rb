# Scope: the Route 17 foot approach, not a Mamoswine mount.
module BlueKalosRoute17Trail
  READY_FILE = "Data/blue-kalos-route17-approach-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_ROUTE17_APPROACH_V1_READY".freeze
  RIDGE_FIND = [3902, "R17_RIDGELINE_FIND", 8, 4].freeze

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

  def self.ridge_contact?(local, map, actor)
    return false unless local && flags.equal?(local) && open? &&
                        map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = RIDGE_FIND
    event = events[id]
    !!(event && event.id == id && event.name == name && event.map_id == map.map_id &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.rare_candy
    return false if @ridge_claim_active
    local, map, actor, bag = flags, $game_map, $game_player, $bag
    return false unless ridge_contact?(local, map, actor) && bag && bag.respond_to?(:quantity) &&
                        !local.key?("r17_ridge_rare_candy")
    item = GameData::Item.try_get(:RARECANDY)
    return false unless item && item.respond_to?(:id) && item.id == :RARECANDY
    @ridge_claim_active = true
    begin
      before = bag.quantity(:RARECANDY)
      return false unless pbReceiveItem(:RARECANDY) && bag.quantity(:RARECANDY) == before + 1
      local["r17_ridge_rare_candy"] = true
      true
    ensure
      @ridge_claim_active = false
    end
  end
end
