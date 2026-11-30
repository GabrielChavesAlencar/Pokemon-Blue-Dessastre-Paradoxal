# Local, unmounted callbacks. No riding, monorail or field-move overrides.
module BlueKalosCoumarineCoast
  READY_FILE = "Data/blue-kalos-coumarine-coast-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_COUMARINE_COAST_V1_READY".freeze
  TRAINERS = {
    joren: [:BLUE_KALOS_R12_HIKER, "Joren", "r12_joren_won"],
    amala: [:BLUE_KALOS_R12_BREEDER_F, "Amala", "r12_amala_won"],
    aidan: [:BLUE_KALOS_R12_YOUNGSTER, "Aidan", "r12_aidan_won"],
    foster: [:BLUE_KALOS_R12_BREEDER_M, "Foster", "r12_foster_won"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosRoute12Surf)
    BlueKalosRoute12Surf.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.crossing
    return unless flags
    pbMessage(_INTL("Na Rota 12, vá ao norte para o Rancho Baa de Mer ou siga a leste para Coumarine. Para voltar a Shalour, atravesse a enseada a oeste com Surf."))
  end

  def self.ranch_notice
    return unless flags
    pbMessage(_INTL("Rancho Baa de Mer. A sede fica ao norte e pode ser visitada a pé. Volte à Rota 12 pelo sul. Os currais de Skiddo estão fechados."))
  end

  def self.marina
    return unless flags
    pbMessage(_INTL("Marina de Coumarine. A estação do Bairro Alto ainda está fechada. Para retornar à Rota 12, saia pelo oeste."))
  end

  def self.attract
    local = flags
    return false unless local && ready? && local["r12_tm45_received"] != true
    item = GameData::Item.try_get(:TM45)
    return false unless item && item.respond_to?(:move) && item.move == :ATTRACT
    return false unless pbReceiveItem(:TM45)
    local["r12_tm45_received"] = true
    pbMessage(_INTL("Criadora: Volte sempre ao rancho!"))
    true
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && ready?
    kind, name, win = info
    return false if local[win] == true
    return false unless defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        BlueKalosOpening.has_partner? && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(kind, name, 0)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local)
    local[win] = true
    true
  end
end
