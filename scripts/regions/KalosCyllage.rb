# Kalos-only Cyllage callbacks; no global field move or checkpoint hooks.
module BlueKalosCyllage
  REGION = "KALOS".freeze
  BADGE = "CLIFF".freeze
  READY_FILE = "Data/blue-kalos-cyllage-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_CYLLAGE_V1_READY".freeze
  GRANT = :BLUE_KALOS_GRANT
  TRAINERS = {
    Didier: :BLUE_KALOS_CYLLAGE_ACE_M, Manon: :BLUE_KALOS_CYLLAGE_ACE_F,
    Craig: :BLUE_KALOS_CYLLAGE_HIKER, Bernard: :BLUE_KALOS_CYLLAGE_HIKER
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosGlittering)
    BlueKalosGlittering.flags
  end

  def self.coast_open?
    local = flags
    !!(local && %w[JAWFOSSIL SAILFOSSIL].include?(local["glittering_fossil"]) &&
      %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].all? { |key| local[key] == true })
  end

  def self.coast_blocked
    return unless flags
    pbMessage(_INTL("A passagem para Cyllage só abre depois de falar com o cientista da Caverna Cintilante e receber um fóssil."))
  end

  def self.coast_sign
    return unless flags
    if coast_open?
      pbMessage(_INTL("Cyllage fica ao norte. Para voltar a Ambrette, entre pelo aquário ao sul."))
    else
      coast_blocked
    end
  end

  def self.town_guide
    return unless coast_open?
    pbMessage(_INTL("A trilha na encosta leva ao ginásio de Grant. O Centro Pokémon fica ao pé da subida."))
  end

  def self.center
    return false unless coast_open? && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Enfermeira: Descansar seus Pokémon?"))
    $player.heal_party
    # Native healing only; regional blackout is not wired for Kalos here.
    pbMessage(_INTL("Seus Pokémon recuperaram toda a energia."))
    true
  end

  def self.battle_ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.battle(kind, name)
    return false unless battle_ready? && BlueKalosOpening.has_partner?
    return false unless $game_temp && $game_temp.battle_rules.empty?
    return false if BattleCreationHelperMethods.skip_battle?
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
    return false unless local && coast_open? && TRAINERS.key?(key)
    records = local["cyllage_trainer_wins"]
    return false unless records.nil? || records.is_a?(Hash)
    return false if records && records[key.to_s] == true
    return false unless battle(TRAINERS.fetch(key), key.to_s) && flags.equal?(local)
    local["cyllage_trainer_wins"] ||= {}
    local["cyllage_trainer_wins"][key.to_s] = true
    true
  end

  def self.rock_tomb(local)
    return false if local["cyllage_tm39_received"] == true
    tm = GameData::Item.try_get(:TM39)
    unless tm && tm.respond_to?(:move) && tm.move == :ROCKTOMB
      pbMessage(_INTL("A MT de Rock Tomb ainda não está disponível nesta edição."))
      return false
    end
    unless pbReceiveItem(:TM39)
      pbMessage(_INTL("Grant: Volte quando houver espaço para receber a MT."))
      return false
    end
    local["cyllage_tm39_received"] = true
    true
  end

  def self.grant
    local = flags
    return false unless local && coast_open? && defined?(BlueRegions)
    state = BlueKalosOpening.regional_state
    return false unless state && BlueRegions.known?(REGION) &&
      BlueRegions.unlocked(state).include?(REGION) && state["achievements"].is_a?(Hash) &&
      BlueRegions.info(REGION)["milestones"].include?(BADGE)
    old = state["achievements"][REGION]
    return false unless old.nil? || old.is_a?(Array)
    if BlueRegions.local_achievements(state, REGION).include?(BADGE)
      return rock_tomb(local) if local["cyllage_grant_won"] == true && local["cyllage_tm39_received"] != true
      pbMessage(_INTL("Grant: A Insígnia Penhasco já marca sua vitória."))
      return false
    end
    pbMessage(_INTL("Grant: Vamos ver até onde você chegou na escalada!"))
    return false unless battle(GRANT, "Grant") && flags.equal?(local) &&
                        BlueKalosOpening.regional_state.equal?(state)
    return false unless BlueRegions.award(state, REGION, BADGE) == true
    local["cyllage_grant_won"] = true
    pbMessage(_INTL("Grant: Você conquistou a Insígnia Penhasco!"))
    rock_tomb(local)
    true
  end
end
