# Gym completion proof is local to Kalos and independent of campaign links.
module BlueKalosSnowbelleGym
  READY_FILE = "Data/blue-kalos-snowbelle-gym-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_SNOWBELLE_GYM_V1_READY".freeze
  REGION = "KALOS".freeze
  BADGE = "ICEBERG".freeze
  PREVIOUS = %w[BUG CLIFF RUMBLE PLANT VOLTAGE FAIRY PSYCHIC].freeze
  TRAINERS = {
    imelda: [:BLUE_KALOS_SNOWBELLE_ACE_F, "Imelda"],
    viktor: [:BLUE_KALOS_SNOWBELLE_ACE_M, "Viktor"],
    shannon: [:BLUE_KALOS_SNOWBELLE_ACE_F, "Shannon"],
    theo: [:BLUE_KALOS_SNOWBELLE_ACE_M, "Theo"]
  }.freeze
  WINGS = {west: [1, [:imelda, :viktor]], east: [3, [:shannon, :theo]]}.freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.flags
    BlueKalosPokemonVillage.flags if defined?(BlueKalosPokemonVillage)
  end

  def self.prior_badges?(local, state)
    return false unless local && state && defined?(BlueRegions) && BlueRegions.known?(REGION) &&
                        BlueRegions.unlocked(state).include?(REGION) && local["anistar_olympia_won"] == true
    # local_achievements intersects lists and would hide duplicate entries;
    # a missing or malformed registry belongs to no accepted progression.
    registry = state["achievements"]
    return false unless registry.is_a?(Hash)
    awards = registry[REGION]
    allowed = BlueRegions.info(REGION)["milestones"]
    return false unless awards.is_a?(Array) && awards.length == awards.uniq.length &&
                        awards.all? { |key| key.is_a?(String) && allowed.include?(key) }
    PREVIOUS.all? { |key| awards.include?(key) }
  end

  def self.gym_open?
    local = flags
    !!(ready? && local && BlueKalosPokemonVillage.wulfric_met? &&
      prior_badges?(local, BlueKalosOpening.regional_state))
  end

  def self.gym_blocked
    return unless flags
    if BlueKalosPokemonVillage.wulfric_met?
      pbMessage(_INTL("O desafio exige as sete insígnias anteriores e a vitória local sobre Olympia."))
    else
      pbMessage(_INTL("Wulfric está na Vila Pokémon, pelo bosque ao sul."))
    end
  end

  def self.won?(local, key)
    local["snowbelle_gym_" + key.to_s + "_won"] == true
  end

  def self.orientation(local, side)
    value = local.fetch("snowbelle_gym_" + side.to_s + "_orientation", 0)
    value.is_a?(Integer) && value.between?(0, 3) ? value : 0
  end

  def self.arena_open?
    local = flags
    !!(local && gym_open? && WINGS.all? { |side, (target, guards)|
      orientation(local, side) == target && guards.all? { |key| won?(local, key) }
    })
  end

  def self.direction_label(index)
    case index
    when 0 then _INTL("norte")
    when 1 then _INTL("leste")
    when 2 then _INTL("sul")
    when 3 then _INTL("oeste")
    end
  end

  def self.guide
    return unless gym_open?
    pbMessage(_INTL("Vença os dois treinadores de cada ala para operar os discos. Cada toque gira um quarto de volta. Aponte os discos para o centro: ala oeste para leste, ala leste para oeste."))
  end

  def self.arena_blocked
    return gym_blocked unless gym_open?
    local = flags
    pbMessage(_INTL("A arena ainda está fechada. Oeste aponta para {1}; leste aponta para {2}. Confira os discos e os treinadores.",
                    direction_label(orientation(local, :west)), direction_label(orientation(local, :east))))
  end

  def self.rotate(side)
    local = flags
    info = WINGS[side]
    return false unless local && info && gym_open?
    unless info[1].all? { |key| won?(local, key) }
      pbMessage(_INTL("Os treinadores desta ala ainda não liberaram o disco."))
      return false
    end
    old = orientation(local, side)
    return false unless pbConfirmMessage(_INTL("O disco aponta para {1}. Girar um quarto de volta?", direction_label(old)))
    return false unless flags.equal?(local) && gym_open? && orientation(local, side) == old
    next_dir = (old + 1) % 4
    local["snowbelle_gym_" + side.to_s + "_orientation"] = next_dir
    pbMessage(_INTL("O disco agora aponta para {1}.", direction_label(next_dir)))
    true
  end

  # Self-contained so the optional Snowbelle sources do not install older gyms.
  def self.native_win?(kind, name)
    return false unless gym_open? && BlueKalosOpening.has_partner? &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        $game_temp && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      TrainerBattle.start_core(kind, name, 0) == 1
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
  end

  def self.battle(key)
    local = flags
    roster = TRAINERS[key]
    return false unless local && roster && gym_open? && !won?(local, key)
    return false unless native_win?(*roster) && flags.equal?(local) && gym_open?
    local["snowbelle_gym_" + key.to_s + "_won"] = true
    true
  end

  def self.iceberg_open?
    local = flags
    state = BlueKalosOpening.regional_state if local
    !!(local && gym_open? && state && local["snowbelle_wulfric_won"] == true &&
      BlueRegions.local_achievements(state, REGION).include?(BADGE))
  end

  def self.ice_beam(local)
    return false if local["snowbelle_tm13_received"] == true
    item = GameData::Item.try_get(:TM13)
    return false unless item && item.respond_to?(:move) && item.move == :ICEBEAM
    unless pbReceiveItem(:TM13)
      pbMessage(_INTL("Wulfric: A MT fica guardada até haver espaço na sua mochila."))
      return false
    end
    local["snowbelle_tm13_received"] = true
    true
  end

  def self.wulfric
    local = flags
    return false unless local && arena_open?
    state = BlueKalosOpening.regional_state
    return false unless prior_badges?(local, state) && state["achievements"].is_a?(Hash) &&
                        BlueRegions.info(REGION)["milestones"].include?(BADGE)
    badges = state["achievements"][REGION]
    return false unless badges.is_a?(Array)
    if BlueRegions.local_achievements(state, REGION).include?(BADGE)
      return iceberg_open? && ice_beam(local)
    end
    pbMessage(_INTL("Wulfric: Vi como cuidou dos Pokémon na vila. Agora vamos batalhar."))
    return false unless native_win?(:BLUE_KALOS_WULFRIC_LEADER, "Wulfric") &&
                        flags.equal?(local) && BlueKalosOpening.regional_state.equal?(state) && arena_open?
    return false unless BlueRegions.award(state, REGION, BADGE) == true
    local["snowbelle_wulfric_won"] = true
    pbMessage(_INTL("Wulfric: Você conquistou a Insígnia Iceberg!"))
    ice_beam(local)
    true
  end
end
