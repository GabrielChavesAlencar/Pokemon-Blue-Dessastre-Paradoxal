# Native first Korrina encounter; neither gym badge nor Mega ability here.
module BlueKalosGeosenge
  READY_FILE = "Data/blue-kalos-geosenge-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_GEOSENGE_V1_READY".freeze
  FLARE_KEYS = %w[r10_flare_one r10_flare_two r10_flare_three].freeze
  TRAINERS = {
    flare_one: [:BLUE_KALOS_R10_FLARE_M, "Recruta", 1, FLARE_KEYS[0]],
    flare_two: [:BLUE_KALOS_R10_FLARE_F, "Recruta", 2, FLARE_KEYS[1]],
    flare_three: [:BLUE_KALOS_R10_FLARE_F, "Recruta", 3, FLARE_KEYS[2]],
    korrina: [:BLUE_KALOS_KORRINA_ROUTE, "Korrina", 0, "geosenge_korrina_won"],
    emanuel: [:BLUE_KALOS_R11_PSYCHIC, "Emanuel", 0, "r11_emanuel_won"],
    gerardine: [:BLUE_KALOS_R11_FIGHTER, "Gerardine", 0, "r11_gerardine_won"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosCyllageField) && BlueKalosCyllageField.route_open?
    BlueKalosCyllageField.flags
  end

  def self.geo_open?
    local = flags
    !!(local && FLARE_KEYS.all? { |key| local[key] == true })
  end

  def self.geo_blocked
    return unless flags
    pbMessage(_INTL("A Equipe Flare bloqueia a saída norte. Vença os três recrutas da Trilha Menir."))
  end

  def self.r11_open?
    local = flags
    !!(local && geo_open? && local["geosenge_korrina_won"] == true)
  end

  def self.r11_blocked
    return unless flags
    pbMessage(_INTL("Korrina espera por você perto da saída leste de Geosenge."))
  end

  def self.menhir_sign
    return unless flags
    pbMessage(_INTL("Trilha Menir. Geosenge fica ao norte e Cyllage ao sul. Há um desvio lateral que exige Strength."))
  end

  def self.scout
    return unless geo_open?
    pbMessage(_INTL("Recruta: Estas pedras escondem segredos que você não conhece."))
    pbMessage(_INTL("O recruta recua em direção às rochas. A entrada continua fechada."))
    true
  end

  def self.r11_sign
    return unless r11_open?
    pbMessage(_INTL("A trilha sobe até a Caverna dos Reflexos. A boca da caverna adiante ainda está fechada."))
  end

  def self.heal
    return false unless geo_open? && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Enfermeira: Quer descansar seus Pokémon?"))
    $player.heal_party
    pbMessage(_INTL("Seus Pokémon foram recuperados."))
    true
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.battle_position(actor)
    return nil unless actor && actor.respond_to?(:x) && actor.respond_to?(:y) &&
                      actor.respond_to?(:direction)
    [actor.x, actor.y, actor.direction]
  end

  def self.battle_source?(key, local, map, actor, player, temp, position)
    return false unless local && flags.equal?(local) && map && $game_map.equal?(map) &&
                        actor && $game_player.equal?(actor) && position &&
                        battle_position(actor) == position &&
                        player && $player.equal?(player) && temp && $game_temp.equal?(temp)
    return false if key == :korrina && !geo_open?
    return false if [:emanuel, :gerardine].include?(key) && !r11_open?
    true
  end

  def self.battle_available?(temp)
    ready? && BlueKalosOpening.has_partner? && temp.respond_to?(:battle_rules) &&
      temp.battle_rules.is_a?(Hash) && temp.battle_rules.empty? &&
      !BattleCreationHelperMethods.skip_battle?
  end

  def self.battle(key)
    return false if @battle_active
    local = flags
    info = TRAINERS[key]
    return false unless local && info
    kind, name, version, outcome_key = info
    if local[outcome_key] == true
      pbMessage(_INTL("Korrina: Nos vemos em Shalour!")) if key == :korrina
      return false
    end
    map, actor, player, temp = $game_map, $game_player, $player, $game_temp
    position = battle_position(actor)
    return false unless battle_source?(key, local, map, actor, player, temp, position) &&
                        battle_available?(temp)
    @battle_active = true
    begin
      if key == :korrina
        pbMessage(_INTL("Korrina: Meus Lucario querem enfrentar sua equipe!"))
        # The dialogue may yield to other callbacks. Do not commandeer their
        # battle rules or start a match in an old map/player context.
        return false unless battle_source?(key, local, map, actor, player, temp, position) &&
                            local[outcome_key] != true && battle_available?(temp)
      end
      setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
      rules = temp.battle_rules
      owned_rules = rules.dup
      begin
        decision = TrainerBattle.start_core(kind, name, version)
      rescue StandardError
        # Clear only this battle's still-owned rules, never another callback's.
        if $game_temp.equal?(temp) && temp.battle_rules.equal?(rules) && rules == owned_rules
          temp.clear_battle_rules
        end
        raise
      end
      return false unless decision == 1 && local[outcome_key] != true &&
                          battle_source?(key, local, map, actor, player, temp, position)
      local[outcome_key] = true
      if key == :korrina
        pbMessage(_INTL("Korrina: Boa batalha! A próxima vez será em Shalour."))
      end
      true
    ensure
      @battle_active = false
    end
  end
end
