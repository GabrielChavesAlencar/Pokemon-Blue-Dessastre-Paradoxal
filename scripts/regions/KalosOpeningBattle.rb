# Kalos-only event handlers. A future caller must have compiled the PBS,
# installed the actual maps and written the dedicated readiness marker.
module BlueKalosOpeningBattle
  REGION = "KALOS".freeze
  BADGE = "BUG".freeze
  READY_FILE = "Data/blue-kalos-opening-battle-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_OPENING_BATTLE_V1_READY".freeze
  VIOLA_TYPE = :BLUE_KALOS_VIOLA
  TRAINER_TYPE = :BLUE_KALOS_OPENING_TRAINER
  TRAINERS = {
    Austin: "Austin", Joey: "Joey", Anna: "Anna", Lise: "Lise",
    Oliver: "Oliver", Ella: "Ella", Bridget: "Bridget", Brighton: "Brighton",
    David: "David", Zachary: "Zachary", Charlotte: "Charlotte"
  }.freeze

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.can_fight?
    defined?(BlueKalosOpening) && BlueKalosOpening.flags && BlueKalosOpening.route2_open?
  end

  def self.trainer(key)
    return false unless can_fight? && ready?
    name = TRAINERS[key]
    return false unless name
    flags = BlueKalosOpening.flags
    defeats = flags["trainer_wins"]
    return false unless defeats.nil? || defeats.is_a?(Hash)
    if defeats && defeats[key.to_s] == true
      pbMessage(_INTL("Quero treinar para a nossa próxima batalha!"))
      return false
    end
    return false unless TrainerBattle.start(TRAINER_TYPE, name, 0) == true
    flags["trainer_wins"] ||= {}
    flags["trainer_wins"][key.to_s] = true
    true
  end

  def self.infestation_reward(flags)
    return false if flags["viola_tm83_received"] == true
    item = GameData::Item.try_get(:TM83)
    unless item && item.respond_to?(:move) && item.move == :INFESTATION
      pbMessage(_INTL("A TM de Infestation ainda não está disponível nesta edição."))
      return false
    end
    unless pbReceiveItem(:TM83)
      pbMessage(_INTL("Volte quando houver espaço para receber a TM."))
      return false
    end
    flags["viola_tm83_received"] = true
    true
  end

  def self.viola
    return false unless can_fight? && ready? && defined?(BlueRegions)
    state = BlueKalosOpening.regional_state
    flags = BlueKalosOpening.flags
    return false unless BlueRegions.known?(REGION) && BlueRegions.unlocked(state).include?(REGION)
    return false unless state["achievements"].is_a?(Hash)
    prior = state["achievements"][REGION]
    return false unless prior.nil? || prior.is_a?(Array)
    if BlueRegions.local_achievements(state, REGION).include?(BADGE)
      return infestation_reward(flags) if flags["viola_defeated"] == true &&
                                      flags["viola_tm83_received"] != true
      pbMessage(_INTL("Viola: A Insígnia Inseto já marca sua vitória em Santalune."))
      return false
    end
    pbMessage(_INTL("Viola: Vamos guardar uma imagem desta batalha!"))
    return false unless TrainerBattle.start(VIOLA_TYPE, "Viola", 0) == true
    # The existing authorized achievement grants the related crystal through
    # its shared count. Never mutate native badges or grant a second crystal.
    return false unless BlueRegions.award(state, REGION, BADGE) == true
    flags["viola_defeated"] = true
    pbMessage(_INTL("Viola: Fantástico! Você conquistou a Insígnia Inseto."))
    infestation_reward(flags)
    true
  end
end
