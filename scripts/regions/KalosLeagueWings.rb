# Extra chambers reuse the same registrar, attempt and native result handling.
module BlueKalosLeagueWings
  READY_FILE = "Data/blue-kalos-league-wings-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LEAGUE_WINGS_V1_READY".freeze
  ROSTERS = {wikstrom: [:BLUE_KALOS_E4_WIKSTROM, "Wikstrom"].freeze,
             drasna: [:BLUE_KALOS_E4_DRASNA, "Drasna"].freeze}.freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.room_open?
    !!(ready? && defined?(BlueKalosLeagueEntry) && BlueKalosLeagueEntry.room_open?)
  end

  def self.roster_for(key)
    return nil unless room_open?
    ROSTERS[key]
  end

  def self.all_rooms_clear?
    return false unless room_open?
    attempt = BlueKalosLeagueEntry.attempt
    !!(attempt && BlueKalosLeagueEntry::CHAMBER_KEYS.all? { |key| attempt["wins"][key] == true })
  end

  def self.blocked
    return unless defined?(BlueKalosLeagueEntry)
    if ready?
      BlueKalosLeagueEntry.room_blocked
    else
      pbMessage(_INTL("A câmara não está disponível. A saída do vestíbulo permanece livre."))
    end
  end

  def self.notice
    return unless defined?(BlueKalosLeagueEntry)
    return BlueKalosLeagueEntry.notice unless ready?
    if all_rooms_clear?
      pbMessage(_INTL("As quatro câmaras foram vencidas nesta tentativa. A passagem além delas continua fechada."))
    elsif room_open?
      record = BlueKalosLeagueEntry.attempt
      count = BlueKalosLeagueEntry::CHAMBER_KEYS.count { |key| record && record["wins"][key] == true }
      pbMessage(_INTL("Câmaras vencidas nesta tentativa: {1}/4. Forja e Dragões ficam ao norte.", count))
    else
      pbMessage(_INTL("Registre uma tentativa no balcão para desafiar as quatro câmaras. Saída livre ao sul."))
    end
  end
end
