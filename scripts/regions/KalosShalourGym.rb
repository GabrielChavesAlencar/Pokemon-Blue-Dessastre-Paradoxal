# Source-only. The true Tower rival victory must exist before the gym is accessible.
module BlueKalosShalourGym
  REGION = "KALOS".freeze
  BADGE = "RUMBLE".freeze
  READY_FILE = "Data/blue-kalos-shalour-gym-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_SHALOUR_GYM_V1_READY".freeze
  TRAINERS = {
    shun: [:BLUE_KALOS_SHALOUR_SKATER_M, "Shun", "shalour_shun_won"],
    dash: [:BLUE_KALOS_SHALOUR_SKATER_M, "Dash", "shalour_dash_won"],
    rolanda: [:BLUE_KALOS_SHALOUR_SKATER_F, "Rolanda", "shalour_rolanda_won"],
    kate: [:BLUE_KALOS_SHALOUR_SKATER_F, "Kate", "shalour_kate_won"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosReflection)
    BlueKalosReflection.flags
  end

  def self.gym_open?
    !!(flags && defined?(BlueKalosShalourTower) &&
      BlueKalosShalourTower.respond_to?(:gym_open?) && BlueKalosShalourTower.gym_open? == true)
  end

  def self.gym_blocked
    return unless flags
    pbMessage(_INTL("Antes de desafiar Korrina no ginásio, vença seu rival na sala do conselho da Torre Mestra."))
  end

  def self.wins(local)
    TRAINERS.values.count { |info| local[info[2]] == true }
  end

  def self.arena_open?
    local = flags
    !!(local && gym_open? && wins(local) == TRAINERS.length)
  end

  def self.arena_blocked
    local = flags
    return unless local
    pbMessage(_INTL("A plataforma está fechada. Treinadores vencidos na pista: {1}/{2}.",
                    wins(local), TRAINERS.length))
  end

  def self.town_sign
    return unless flags
    pbMessage(_INTL("Ginásio de Shalour. Especialidade: Pokémon do tipo Lutador."))
  end

  def self.guide
    return unless flags
    pbMessage(_INTL("Percorra as duas pistas e vença os quatro patinadores. A plataforma de Korrina abre quando as quatro vitórias estiverem registradas."))
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.battle(kind, name)
    return false unless ready? && BlueKalosOpening.has_partner? && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      TrainerBattle.start_core(kind, name, 0) == 1
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
  end

  def self.trainer(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && gym_open?
    kind, name, outcome = info
    return false if local[outcome] == true
    return false unless battle(kind, name) && flags.equal?(local)
    local[outcome] = true
    pbMessage(_INTL("A passagem para Korrina acaba de abrir!")) if wins(local) == TRAINERS.length
    true
  end

  def self.claim_tm(local)
    return false if local["shalour_tm98_received"] == true
    tm = GameData::Item.try_get(:TM98)
    unless tm && tm.respond_to?(:move) && tm.move == :POWERUPPUNCH
      pbMessage(_INTL("A MT de Power-Up Punch ainda não está disponível nesta edição."))
      return false
    end
    unless pbReceiveItem(:TM98)
      pbMessage(_INTL("Korrina: Volte quando houver espaço para a MT."))
      return false
    end
    local["shalour_tm98_received"] = true
    true
  end

  def self.korrina
    local = flags
    return false unless local && arena_open? && ready? && defined?(BlueRegions)
    state = BlueKalosOpening.regional_state
    return false unless state && BlueRegions.known?(REGION) &&
                        BlueRegions.unlocked(state).include?(REGION) &&
                        state["achievements"].is_a?(Hash) &&
                        BlueRegions.info(REGION)["milestones"].include?(BADGE)
    old = state["achievements"][REGION]
    return false unless old.nil? || old.is_a?(Array)
    if BlueRegions.local_achievements(state, REGION).include?(BADGE)
      return claim_tm(local) if local["shalour_korrina_won"] == true && local["shalour_tm98_received"] != true
      pbMessage(_INTL("Korrina: A Insígnia Rumble já é sua."))
      return false
    end
    pbMessage(_INTL("Korrina: Vamos ver o ritmo da sua equipe!"))
    return false unless battle(:BLUE_KALOS_SHALOUR_LEADER, "Korrina") && flags.equal?(local) &&
                        BlueKalosOpening.regional_state.equal?(state)
    return false unless BlueRegions.award(state, REGION, BADGE) == true
    local["shalour_korrina_won"] = true
    pbMessage(_INTL("Korrina: Você conquistou a Insígnia Rumble!"))
    claim_tm(local)
    true
  end
end
