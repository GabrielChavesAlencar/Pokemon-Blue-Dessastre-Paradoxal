# Gate only the authored east/south progression, never either return route.
module BlueKalosAutumnRoutes
  READY_FILE = "Data/blue-kalos-autumn-routes-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_AUTUMN_ROUTES_V1_READY".freeze
  TRAINERS = {silas: [:BLUE_KALOS_AUTUMN_RANGER, "Silas", "kalos_r15_silas_won"],
              nara: [:BLUE_KALOS_AUTUMN_WALKER, "Nara", "kalos_r16_nara_won"]}.freeze

  def self.flags
    return nil unless defined?(BlueKalosBallFactory)
    BlueKalosBallFactory.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.open?
    !!(flags && ready? && defined?(BlueKalosLaverreTrail) &&
      BlueKalosLaverreTrail.route_open? && BlueKalosLaverreGym.fairy_open? &&
      BlueKalosBallFactory.factory_safe?)
  end

  def self.blocked
    return unless flags
    if ready?
      pbMessage(_INTL("A passagem exige que a presidência confirme o fim da crise na fábrica."))
    else
      pbMessage(_INTL("O caminho ainda está interditado."))
    end
  end

  def self.district_sign
    return unless flags
    if open?
      pbMessage(_INTL("Laverre. Fábrica ao norte. Saída leste para a Rota 15; a Rota 16 começa no ramal sul."))
    else
      BlueKalosBallFactory.district_sign
    end
  end

  def self.route15_sign
    return unless flags
    pbMessage(_INTL("Rota 15. Siga ao sul para a Rota 16 ou a oeste para voltar a Laverre."))
  end

  def self.route16_sign
    return unless flags
    pbMessage(_INTL("Rota 16. A trilha forma um circuito. O retorno à Rota 15 está ao norte."))
  end

  def self.north_frontier
    return unless flags
    pbMessage(_INTL("Fim do trecho aberto, a leste da trilha. A passagem para Dendemille está interditada."))
  end

  def self.west_frontier
    return unless flags
    pbMessage(_INTL("Fim do trecho aberto a oeste. A volta a Laverre é pela Rota 15."))
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && open?
    kind, name, receipt = info
    return false if local[receipt] == true
    return false unless BlueKalosLaverreGym.native_win?(kind, name) && flags.equal?(local) && open?
    local[receipt] = true
    true
  end
end
