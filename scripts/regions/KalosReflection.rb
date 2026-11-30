# Ordinary cave encounters/trainers and one-time rewards, not a regional badge gate.
module BlueKalosReflection
  READY_FILE = "Data/blue-kalos-reflection-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_REFLECTION_V1_READY".freeze
  R11_DUO = [:BLUE_KALOS_R11_BRAINS_BRAWN, "Frank & Sly", 0].freeze
  R11_DUO_WON = "r11_frank_sly_won".freeze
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

  def self.cave_reached_before?(local)
    return true if TRAINERS.values.any? { |_, _, win| local[win] == true }
    return false unless local["shalour_korrina_won"] == true && defined?(BlueRegions) &&
                        BlueRegions.known?("KALOS")
    state = BlueKalosOpening.regional_state
    !!(state && BlueRegions.local_achievements(state, "KALOS").include?("RUMBLE"))
  end

  def self.cave_open?
    local = flags
    # Authentic progress already recorded inside or beyond the cave remains
    # usable; it does not acquire a fabricated R11 victory proof.
    !!(local && ready? && (local[R11_DUO_WON] == true || cave_reached_before?(local)))
  end

  def self.cave_blocked
    return unless flags
    pbMessage(_INTL("A entrada da Caverna dos Reflexos exige vencer Frank e Sly em uma Batalha em Dupla. Fale com eles no posto da trilha."))
  end

  def self.r11_double_contact?(local, map, actor, player)
    return false unless local && flags.equal?(local) && ready? && !local.key?(R11_DUO_WON) &&
                        $player.equal?(player) && player && map && $game_map.equal?(map) &&
                        map.respond_to?(:events) && actor && $game_player.equal?(actor) &&
                        actor.respond_to?(:pbFacingEvent)
    events = map.events
    marker = events[1303] if events.is_a?(Hash)
    !!(marker && marker.name == "KALOS_R11_CAVE_SIGN" && marker.id == 1303 &&
       marker.map_id == map.map_id && [marker.x, marker.y] == [24, 9] &&
       actor.pbFacingEvent(true).equal?(marker))
  end

  def self.r11_double_ready?(player, temp)
    player.respond_to?(:able_pokemon_count) && player.able_pokemon_count >= 2 &&
      temp && $game_temp.equal?(temp) && temp.battle_rules.empty? &&
      defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
      GameData::Trainer.exists?(*R11_DUO) && defined?(TrainerBattle) &&
      TrainerBattle.respond_to?(:start_core) && defined?(BattleCreationHelperMethods) &&
      BattleCreationHelperMethods.respond_to?(:skip_battle?) && !BattleCreationHelperMethods.skip_battle?
  end

  def self.r11_double(local, map, actor, player)
    return false if @r11_double_active || !r11_double_contact?(local, map, actor, player)
    temp = $game_temp
    unless r11_double_ready?(player, temp)
      pbMessage(_INTL("Frank e Sly: Prepare dois Pokémon aptos para a dupla. Você pode voltar a Geosenge pelo oeste."))
      return false
    end
    @r11_double_active = true
    begin
      return false unless pbConfirmMessage(_INTL("Frank e Sly: Quer nos desafiar em uma Batalha em Dupla?"))
      return false unless r11_double_contact?(local, map, actor, player) &&
                          r11_double_ready?(player, temp)
      begin
        setBattleRule("double", "nopartner", "canlose", "cannotrun", "outcome", -1)
        outcome = TrainerBattle.start_core(*R11_DUO)
      rescue StandardError
        temp.clear_battle_rules if $game_temp.equal?(temp)
        raise
      end
      return false unless outcome == 1 && r11_double_contact?(local, map, actor, player)
      local[R11_DUO_WON] = true
      pbMessage(_INTL("Frank e Sly: Vocês venceram! A entrada da caverna fica logo a leste."))
    ensure
      @r11_double_active = false
    end
    true
  end

  def self.route_sign
    return false if @r11_double_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return false unless local
    pbMessage(_INTL("A entrada da Caverna dos Reflexos fica a leste. Atravesse a caverna para chegar a Shalour."))
    return false if local[R11_DUO_WON] == true
    r11_double(local, map, actor, player)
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
