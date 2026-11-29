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

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && open? && !won?(local, key)
    if key == :mable && !guards_clear?(local)
      pbMessage(_INTL("Mable: Meus recrutas ainda estão de guarda."))
      return false
    end
    return false unless BlueKalosLaverreGym.native_win?(*info) && flags.equal?(local) && open?
    local["kalos_frost_" + key.to_s + "_won"] = true
    if key == :mable
      pbMessage(_INTL("O refúgio está livre da Flare. Confira como o Abomasnow está."))
    end
    true
  end

  def self.abomasnow
    local = flags
    return false unless local && open?
    unless guards_clear?(local) && won?(local, :mable)
      pbMessage(_INTL("O Abomasnow está acuado. A Flare ainda não abandonou o refúgio."))
      return false
    end
    unless crisis_resolved?
      local["kalos_frost_abomasnow_safe"] = true
      pbMessage(_INTL("O Abomasnow se acalma. O refúgio voltou a ficar seguro."))
    end
    return false if local["kalos_frost_abomasite_received"] == true
    return false unless GameData::Item.try_get(:ABOMASITE) && pbReceiveItem(:ABOMASITE)
    local["kalos_frost_abomasite_received"] = true
    true
  end

  def self.frost_breath
    local = flags
    return false unless local && open? && local["kalos_frost_tm79_received"] != true
    tm = GameData::Item.try_get(:TM79)
    return false unless tm && tm.respond_to?(:move) && tm.move == :FROSTBREATH
    return false unless pbReceiveItem(:TM79)
    local["kalos_frost_tm79_received"] = true
    true
  end
end
