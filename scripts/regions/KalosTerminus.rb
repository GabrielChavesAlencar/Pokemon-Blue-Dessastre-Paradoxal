# Static chamber encounter. This source is not auto-mounted.
module BlueKalosTerminus
  READY_FILE = "Data/blue-kalos-terminus-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_TERMINUS_V1_READY".freeze
  RECEIPT = "kalos_terminus_zygarde_v1".freeze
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
    # snapshot. It persists across attempts; AZ is not a Terminus prerequisite.
    ready? && local && BlueKalosLeagueHall.archive(local)
  end

  def self.deep_open?
    !!hall_valid?(flags)
  end

  def self.entry_sign
    pbMessage(_INTL("A passagem ao norte leva à galeria. É possível voltar à Rota 18 pela saída sul."))
  end

  def self.deep_sign
    pbMessage(_INTL("A câmara profunda só abre depois de registrar a equipe vencedora no Hall regional."))
  end

  def self.deep_blocked
    pbMessage(_INTL("A câmara ainda está fechada. A saída para a Rota 18 permanece livre."))
  end

  def self.return_sign
    pbMessage(_INTL("O caminho ao sul leva de volta à galeria."))
  end

  def self.foe
    data = GameData::Species.try_get(:ZYGARDE)
    return nil unless data && data.form == 0 && data.form_name == "50% Forme"
    return nil unless GameData::Ability.try_get(:AURABREAK)
    index = data.abilities.index(:AURABREAK)
    return nil unless index && index <= 1
    pokemon = Pokemon.new(:ZYGARDE, LEVEL)
    pokemon.shiny = false
    pokemon.super_shiny = false
    pokemon.ability_index = index
    return nil unless pokemon.form_simple == 0 && pokemon.ability_id == :AURABREAK
    pokemon
  end

  def self.interact
    local = flags
    return deep_blocked unless hall_valid?(local)
    if local.key?(RECEIPT)
      case local[RECEIPT]
      when "caught"
        pbMessage(_INTL("O nicho está vazio. Zygarde já foi capturado nesta jornada."))
      when "ko_pending_policy"
        pbMessage(_INTL("Zygarde foi nocauteado. O nicho continua fechado para novos encontros."))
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
    return false unless pbConfirmMessage(_INTL("Você sente a presença de Zygarde. Quer se aproximar?"))
    return false unless flags.equal?(local) && hall_valid?(local) && !local.key?(RECEIPT) &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    zygarde = foe
    unless zygarde
      pbMessage(_INTL("O encontro não está disponível nesta base. A saída continua livre."))
      return false
    end
    @engaged = true
    begin
      # A loss here uses the native canLose behavior (no transfer out of the
      # isolated cluster). No variable ID or special capture grant is used.
      setBattleRule("single", "nopartner", "canRun", "canLose", "outcome", -1)
      decision = WildBattle.start_core(zygarde)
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
      pbMessage(_INTL("O encontro não foi concluído. Você pode sair pela galeria ao sul."))
    end
    false
  end
end
