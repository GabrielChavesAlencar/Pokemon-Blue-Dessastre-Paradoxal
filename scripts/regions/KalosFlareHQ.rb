# Lab dossier and the HQ perimeter, without enabling any final machinery.
module BlueKalosFlareHQ
  READY_FILE = "Data/blue-kalos-flare-hq-perimeter-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_FLARE_HQ_PERIMETER_V1_READY".freeze
  DOSSIER_EVENT = [4302, "HQ_LOCATION_DOSSIER", 12, 4].freeze
  TRAINERS = {
    xerosic: [:BLUE_KALOS_FLARE_XEROSIC, "Xerosic"],
    sentry: [:BLUE_KALOS_HQ_SENTRY, "Entrada"],
    lysandre: [:BLUE_KALOS_HQ_BOSS, "Lysandre"],
    east: [:BLUE_KALOS_HQ_ADMIN, "Vigia Leste"],
    west: [:BLUE_KALOS_HQ_ADMIN, "Vigia Oeste"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosLysandreWings)
    BlueKalosLysandreWings.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.archive_open?
    !!(flags && ready? && BlueKalosLysandreWings.elevator_open?)
  end

  def self.won?(local, key)
    local["kalos_hq_" + key.to_s + "_won"] == true
  end

  def self.address_verified?
    local = flags
    !!(local && archive_open? && won?(local, :xerosic) && local["kalos_hq_dossier_read"] == true)
  end

  def self.hq_open?
    local = flags
    !!(local && address_verified? && won?(local, :sentry))
  end

  def self.inner_open?
    local = flags
    !!(local && hq_open? && won?(local, :lysandre))
  end

  def self.perimeter_clear?
    local = flags
    !!(local && inner_open? && [:east, :west].all? { |key| won?(local, key) })
  end

  def self.archive_blocked
    return unless flags
    pbMessage(_INTL("O arquivo exige as credenciais dos Laboratórios Lysandre."))
  end

  def self.archive_post
    return archive_blocked unless archive_open?
    pbMessage(_INTL("Arquivo B3 ao norte. A cabine que volta a B1 está ao sul."))
  end

  def self.dossier
    local, map, actor = flags, $game_map, $game_player
    return false unless local && archive_open? &&
                        BlueKalosLysandreEntry.event_contact?(DOSSIER_EVENT, map, actor)
    unless won?(local, :xerosic)
      pbMessage(_INTL("Xerosic ainda controla este arquivo."))
      return false
    end
    first = local["kalos_hq_dossier_read"] != true
    local["kalos_hq_dossier_read"] = true
    pbMessage(_INTL("O dossiê aponta uma escada atrás dos menires no canto noroeste de Geosenge. Volte pela cabine e siga até lá."))
    first
  end

  def self.town_scout
    unless address_verified?
      BlueKalosGeosenge.scout if defined?(BlueKalosGeosenge)
      return
    end
    pbMessage(_INTL("A entrada fica entre os menires a noroeste. Volte pela escada se precisar sair."))
  end

  def self.hq_blocked
    return unless flags
    if address_verified?
      pbMessage(_INTL("A Flare está de guarda junto aos menires."))
    else
      pbMessage(_INTL("Entre as pedras, a passagem continua oculta."))
    end
  end

  def self.hq_directory
    return unless flags
    pbMessage(_INTL("Portaria subterrânea. A escada sul retorna a Geosenge."))
  end

  def self.inner_blocked
    return unless flags
    pbMessage(_INTL("Lysandre bloqueia a entrada do perímetro interno."))
  end

  def self.deep_seal
    return unless flags
    if perimeter_clear?
      pbMessage(_INTL("O perímetro está livre. O lacre da área mais profunda continua fechado."))
    else
      pbMessage(_INTL("Os guardas laterais ainda ocupam o perímetro."))
    end
  end

  def self.battle_allowed?(key)
    case key
    when :xerosic then archive_open?
    when :sentry then address_verified?
    when :lysandre then hq_open?
    when :east, :west then inner_open?
    else false
    end
  end

  def self.battle(key)
    local = flags
    roster = TRAINERS[key]
    return false unless local && roster && !won?(local, key) && battle_allowed?(key)
    return false unless BlueKalosLaverreGym.native_win?(*roster) &&
                        flags.equal?(local) && battle_allowed?(key)
    local["kalos_hq_" + key.to_s + "_won"] = true
    if key == :xerosic
      pbMessage(_INTL("O arquivo está desprotegido. Leia o dossiê ao fundo."))
    end
    true
  end
end
