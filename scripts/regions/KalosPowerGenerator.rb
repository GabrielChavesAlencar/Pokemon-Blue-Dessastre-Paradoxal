# Local grid only. No shared switch, access override, taxi or Lumiose transfer.
module BlueKalosPowerGenerator
  READY_FILE = "Data/blue-kalos-power-generator-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_POWER_GENERATOR_V1_READY".freeze
  GRID = "kalos_power_grid".freeze
  TRANSMITTING = "USINA_KALOS_RESTORED_V1".freeze
  WING = [:one, :two, :three, :four, :five, :six].freeze
  TRAINERS = {
    one: [:BLUE_KALOS_POWER_GEN_M, "Recruta", 1, "power_gen_flare_1"],
    two: [:BLUE_KALOS_POWER_GEN_M, "Recruta", 2, "power_gen_flare_2"],
    three: [:BLUE_KALOS_POWER_GEN_M, "Recruta", 3, "power_gen_flare_3"],
    four: [:BLUE_KALOS_POWER_GEN_F, "Recruta", 4, "power_gen_flare_4"],
    five: [:BLUE_KALOS_POWER_GEN_F, "Recruta", 5, "power_gen_flare_5"],
    six: [:BLUE_KALOS_POWER_GEN_F, "Recruta", 6, "power_gen_flare_6"],
    admin: [:BLUE_KALOS_POWER_ADMIN, "Administrador", 0, "power_gen_admin_won"],
    aliana: [:BLUE_KALOS_POWER_ALIANA, "Aliana", 0, "power_gen_aliana_won"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosPowerPlant)
    BlueKalosPowerPlant.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.won?(local, stage)
    local && TRAINERS.key?(stage) && local[TRAINERS[stage][3]] == true
  end

  def self.generator_open?
    local = flags
    !!(local && ready? && BlueKalosPowerPlant.hall_open? && local["power_plant_corridor_won"] == true)
  end

  def self.command_open?
    local = flags
    !!(local && generator_open? && WING.all? { |key| won?(local, key) })
  end

  def self.combat_complete?
    local = flags
    !!(local && command_open? && won?(local, :admin) && won?(local, :aliana))
  end

  # Town/transport code must independently authorize its own portals.
  def self.power_online?
    local = flags
    !!(local && combat_complete? && local[GRID] == TRANSMITTING)
  end

  def self.generator_blocked
    return unless flags
    pbMessage(_INTL("O recruta da ala de acesso ainda está protegendo o gerador."))
  end

  def self.command_blocked
    local = flags
    return unless local
    defeated = WING.count { |key| won?(local, key) }
    pbMessage(_INTL("A sala de comando está fechada. Recrutas do gerador vencidos: {1}/{2}.", defeated, WING.size))
  end

  def self.wing_status
    return unless flags
    if power_online?
      pbMessage(_INTL("Rede restabelecida. O gerador voltou a transmitir energia."))
    elsif generator_open?
      pbMessage(_INTL("Ala de acesso livre. A Equipe Flare ainda controla os geradores."))
    else
      BlueKalosPowerPlant.crisis_panel
    end
  end

  def self.road_status
    return unless flags
    if power_online?
      pbMessage(_INTL("A energia foi restabelecida, mas a passagem para Lumiose continua interditada."))
    else
      BlueKalosPowerPlant.lumiose_sign
    end
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && generator_open?
    return false if won?(local, key)
    if key == :admin || key == :aliana
      return false unless command_open?
      if key == :aliana && !won?(local, :admin)
        pbMessage(_INTL("Aliana: O administrador ainda não terminou com você."))
        return false
      end
    end
    return false unless defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        BlueKalosOpening.has_partner? && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    kind, name, version, result_key = info
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      result = TrainerBattle.start_core(kind, name, version)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless result == 1 && flags.equal?(local)
    local[result_key] = true
    if key == :aliana
      pbMessage(_INTL("A Equipe Flare recuou. Agora o console pode restabelecer a transmissão."))
    end
    true
  end

  def self.restore_grid
    local = flags
    return false unless local && ready?
    if power_online?
      pbMessage(_INTL("A rede de energia de Kalos já está em funcionamento."))
      return false
    end
    unless combat_complete?
      pbMessage(_INTL("O comando ainda está bloqueado pela Equipe Flare."))
      return false
    end
    return false unless local[GRID].nil? && pbConfirmMessage(_INTL("Restabelecer a transmissão de energia?"))
    return false unless flags.equal?(local) && combat_complete? && local[GRID].nil?
    local[GRID] = TRANSMITTING
    pbMessage(_INTL("A Usina retomou a transmissão de energia em Kalos."))
    true
  end
end
