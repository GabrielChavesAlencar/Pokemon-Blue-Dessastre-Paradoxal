# Ordinary cave encounters/trainers and one-time rewards, not a regional badge gate.
module BlueKalosReflection
  READY_FILE = "Data/blue-kalos-reflection-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_REFLECTION_V1_READY".freeze
  TRAINERS = {
    lane: [:BLUE_KALOS_REFLECT_HIKER, "Lane", "reflection_lane_won"],
    hedvig: [:BLUE_KALOS_REFLECT_FIGHTER, "Hedvig", "reflection_hedvig_won"],
    monique: [:BLUE_KALOS_REFLECT_ACE, "Monique", "reflection_monique_won"],
    igor: [:BLUE_KALOS_REFLECT_BELT, "Igor", "reflection_igor_won"]
  }.freeze
  REWARDS = {
    nest_ball: [:NESTBALL, nil, "reflection_nest_ball"],
    moon_stone: [:MOONSTONE, nil, "reflection_moon_stone"],
    black_belt: [:BLACKBELT, nil, "reflection_black_belt"],
    flash: [:TM70, :FLASH, "reflection_tierno_flash"],
    gyro_ball: [:TM74, :GYROBALL, "reflection_gyro_ball"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosGeosenge) && BlueKalosGeosenge.r11_open?
    BlueKalosGeosenge.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.route_sign
    return false unless flags
    pbMessage(_INTL("A entrada da Caverna dos Reflexos fica a leste. Atravesse a caverna para chegar a Shalour."))
  end

  def self.junction
    return false unless flags
    pbMessage(_INTL("Para seguir a Shalour, suba pela escada do nordeste. A escada do sudeste desce a uma câmara sem saída."))
  end

  def self.east_sign
    return false unless flags
    pbMessage(_INTL("Saída para Shalour a leste. Para voltar à Rota 11, siga ao sul e atravesse a galeria principal."))
  end

  def self.town_sign
    return false unless flags
    pbMessage(_INTL("Shalour. O Centro Pokémon fica ao norte; a Caverna dos Reflexos, a oeste."))
  end

  def self.heal
    return false unless flags && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Enfermeira: Quer descansar seus Pokémon?"))
    $player.heal_party
    pbMessage(_INTL("Seus Pokémon foram recuperados."))
    true
  end

  def self.battle(key)
    info = TRAINERS[key]
    local = flags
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

  def self.reward(key)
    local = flags
    reward_info = REWARDS[key]
    return false unless local && reward_info && ready?
    item_id, required_move, claimed = reward_info
    return false if local[claimed] == true
    item = GameData::Item.try_get(item_id)
    return false unless item && (!required_move || (item.respond_to?(:move) && item.move == required_move))
    return false unless pbReceiveItem(item_id)
    local[claimed] = true
    true
  end

  def self.tierno
    local = flags
    return false unless local && ready?
    return false if local["reflection_tierno_flash"] == true
    pbMessage(_INTL("Tierno: Os caminhos aqui se parecem. Flash pode ajudar nas cavernas escuras!"))
    reward(:flash)
  end
end
