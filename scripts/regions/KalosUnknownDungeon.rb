# Static chamber encounter. This source is not auto-mounted.
module BlueKalosUnknownDungeon
  READY_FILE = "Data/blue-kalos-unknown-dungeon-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_UNKNOWN_DUNGEON_V1_READY".freeze
  RECEIPT = "kalos_unknown_dungeon_mewtwo_v1".freeze
  LEVEL = 70
  OUTCOMES = {1 => "ko_pending_policy", 4 => "caught"}.freeze

  def self.flags
    BlueKalosLeagueHall.flags if defined?(BlueKalosLeagueHall)
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE &&
      defined?(BlueKalosLeagueHall) && BlueKalosLeagueHall.ready? &&
      defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?)
  rescue IOError, SystemCallError
    false
  end

  def self.hall_valid?(local)
    # The regional archive can only be written after real Diantha + true team
    # snapshot. It persists across attempts; AZ is not a cave prerequisite.
    ready? && local && BlueKalosLeagueHall.archive(local)
  end

  def self.trained_surf?
    return false unless defined?(BlueKalosRoute12Surf) && BlueKalosRoute12Surf.route_open? && $player
    $player.party.any? { |mon| mon && !mon.egg? && !mon.fainted? && mon.hasMove?(:SURF) }
  end

  def self.door_open?
    !!(hall_valid?(flags) && trained_surf?)
  end

  def self.door_blocked
    pbMessage(_INTL("A porta pede o registro do Hall regional e um Pokémon apto que conheça Surf. A travessia de retorno está livre."))
  end

  def self.ferry_offer?
    # Offered only by the physical west-bank event. No flag, TM, fare,
    # legendary result or readiness switch is needed to return.
    pbConfirmMessage(_INTL("Quer pegar a travessia de volta para a margem da vila?"))
  end

  def self.return_sign
    pbMessage(_INTL("A saída fica ao sul. Do lado de fora há uma travessia de volta para a vila."))
  end

  def self.foe
    data = GameData::Species.try_get(:MEWTWO)
    return nil unless data && data.form == 0
    return nil unless GameData::Ability.try_get(:PRESSURE)
    # Native ability indices 0/1 are ordinary, while hidden slots start at 2.
    # Decades can put Pressure in the existing hidden list for base Mewtwo.
    return nil unless data.abilities.is_a?(Array) && data.hidden_abilities.is_a?(Array)
    index = data.abilities.first(2).index(:PRESSURE)
    if index.nil?
      hidden = data.hidden_abilities.index(:PRESSURE)
      return nil if hidden.nil?
      index = hidden + 2
    end
    pokemon = Pokemon.new(:MEWTWO, LEVEL)
    pokemon.shiny = false
    pokemon.super_shiny = false
    pokemon.ability_index = index
    return nil unless pokemon.form_simple == 0 && pokemon.ability_id == :PRESSURE
    pokemon
  end

  def self.interact
    local = flags
    return door_blocked unless hall_valid?(local)
    if local.key?(RECEIPT)
      case local[RECEIPT]
      when "caught"
        pbMessage(_INTL("O nicho está vazio. Mewtwo já foi capturado nesta jornada."))
      when "ko_pending_policy"
        pbMessage(_INTL("Mewtwo foi nocauteado. O nicho continua fechado para novos encontros."))
      else
        pbMessage(_INTL("O registro do encontro não pôde ser lido. A saída está livre."))
      end
      return false
    end
    return false if @engaged
    unless BlueKalosOpening.has_partner? && $game_temp && $game_temp.battle_rules.empty?
      pbMessage(_INTL("Volte com um Pokémon pronto para batalhar."))
      return false
    end
    return false if BattleCreationHelperMethods.skip_battle?
    return false unless pbConfirmMessage(_INTL("Você sente a presença de Mewtwo. Quer se aproximar?"))
    return false unless flags.equal?(local) && hall_valid?(local) && !local.key?(RECEIPT) &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    mewtwo = foe
    unless mewtwo
      pbMessage(_INTL("O encontro não está disponível nesta base. A saída continua livre."))
      return false
    end
    @engaged = true
    begin
      # A loss here uses the native canLose behavior (no transfer out of the
      # isolated cluster). No variable ID or special capture grant is used.
      setBattleRule("single", "nopartner", "canRun", "canLose", "outcome", -1)
      decision = WildBattle.start_core(mewtwo)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    ensure
      @engaged = false
    end
    result = OUTCOMES[decision]
    if result && flags.equal?(local) && !local.key?(RECEIPT)
      # The engine alone stores the Pokémon when decision == 4. A KO puts the
      # encounter on hold, not on an assumed Hall re-entry/cooldown reset.
      local[RECEIPT] = result
      return true
    end
    if [2, 3, 5].include?(decision)
      pbMessage(_INTL("O encontro não foi concluído. Você pode voltar pela saída ao sul."))
    end
    false
  end
end
