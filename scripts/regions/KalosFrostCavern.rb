# Frost Cavern's local story; does not modify Route 17 or unlock travel.
module BlueKalosFrostCavern
  READY_FILE = "Data/blue-kalos-frost-cavern-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_FROST_CAVERN_V1_READY".freeze
  TRAINERS = {
    hiker: [:BLUE_KALOS_FROST_HIKER, "Lino"],
    guard: [:BLUE_KALOS_FROST_GRUNT, "Vigia"],
    patrol: [:BLUE_KALOS_FROST_GRUNT, "Patrulha"],
    mable: [:BLUE_KALOS_FROST_MABLE, "Mable"]
  }.freeze

  STORY_EVENTS = {
    hiker: [3802, "FROST_HIKER", 18, 8].freeze,
    guard: [3801, "FROST_GRUNT_DOCK", 6, 10].freeze,
    patrol: [3802, "FROST_GRUNT_HALL", 17, 10].freeze,
    mable: [3803, "FROST_MABLE", 12, 7].freeze,
    abomasnow: [3804, "FROST_ABOMASNOW", 12, 4].freeze,
    frost_breath: [3802, "FROST_TM79", 21, 16].freeze
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosDendemille)
    BlueKalosDendemille.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.open?
    !!(flags && ready? && BlueKalosDendemille.open?)
  end

  def self.won?(local, key)
    local["kalos_frost_" + key.to_s + "_won"] == true
  end

  def self.guards_clear?(local)
    [:guard, :patrol].all? { |key| won?(local, key) }
  end

  def self.crisis_resolved?
    local = flags
    !!(local && open? && guards_clear?(local) && won?(local, :mable) && local["kalos_frost_abomasnow_safe"] == true)
  end

  def self.blocked
    return unless flags
    pbMessage(_INTL("A trilha norte de Dendemille ainda está fechada."))
  end

  def self.north_post
    return unless flags
    return blocked unless open?
    pbMessage(_INTL("Caverna do Gelo, ao norte. A praça de Dendemille fica atrás deste posto."))
  end

  def self.guide
    return unless open?
    if crisis_resolved?
      pbMessage(_INTL("O Abomasnow está seguro. Você pode voltar a Dendemille pela entrada da caverna."))
    else
      pbMessage(_INTL("A Flare entrou no refúgio. A galeria de gelo tem bancos secos para mudar de direção."))
    end
  end

  def self.ice_sign
    return unless open?
    pbMessage(_INTL("No gelo, siga até o chão seco antes de virar. A galeria tem um ramal curto ao sul."))
  end

  def self.story_contact?(local, key, map, actor, player)
    return false unless STORY_EVENTS.key?(key) && local && flags.equal?(local) && open? &&
                        map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player)
    id, name, x, y = STORY_EVENTS.fetch(key)
    events = map.events
    event = events[id] if events.is_a?(Hash)
    !!(event && event.id == id && event.map_id == map.map_id && event.name == name &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.battle(key)
    return false if @battle_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    info = TRAINERS[key]
    return false unless info && story_contact?(local, key, map, actor, player) && !won?(local, key)
    if key == :mable && !guards_clear?(local)
      pbMessage(_INTL("Mable: Meus recrutas ainda estão de guarda."))
      return false
    end
    @battle_active = true
    begin
      return false unless BlueKalosLaverreGym.native_win?(*info) &&
                          story_contact?(local, key, map, actor, player) && !won?(local, key) &&
                          (key != :mable || guards_clear?(local))
      local["kalos_frost_" + key.to_s + "_won"] = true
      if key == :mable
        pbMessage(_INTL("O refúgio está livre da Flare. Confira como o Abomasnow está."))
      end
      true
    ensure
      @battle_active = false
    end
  end

  def self.abomasnow
    return false if @rescue_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return false unless story_contact?(local, :abomasnow, map, actor, player)
    unless guards_clear?(local) && won?(local, :mable)
      pbMessage(_INTL("O Abomasnow está acuado. A Flare ainda não abandonou o refúgio."))
      return false
    end
    @rescue_active = true
    begin
      unless crisis_resolved?
        local["kalos_frost_abomasnow_safe"] = true
        pbMessage(_INTL("O Abomasnow se acalma. O refúgio voltou a ficar seguro."))
      end
      receipt = "kalos_frost_abomasite_received"
      return false if local[receipt] == true
      return false unless story_contact?(local, :abomasnow, map, actor, player) && crisis_resolved?
      item = GameData::Item.try_get(:ABOMASITE) if defined?(GameData::Item)
      bag = $bag
      return false unless item && item.id == :ABOMASITE && bag && bag.respond_to?(:add_all)
      unless bag.add_all(item.id, 1)
        pbMessage(_INTL("Abra espaço na mochila e volte buscar o presente do Abomasnow."))
        return false
      end
      local[receipt] = true
      pbMessage(_INTL("Você recebeu {1}.", item.portion_name))
      true
    ensure
      @rescue_active = false
    end
  end

  def self.frost_breath
    local = flags
    return false unless story_contact?(local, :frost_breath, $game_map, $game_player, $player) &&
                        local["kalos_frost_tm79_received"] != true
    tm = GameData::Item.try_get(:TM79)
    return false unless tm && tm.respond_to?(:move) && tm.move == :FROSTBREATH
    return false unless pbReceiveItem(:TM79)
    local["kalos_frost_tm79_received"] = true
    true
  end
end
