# Glittering Cave's local story. Does not install hooks, project-wide
# variables or a Rhyhorn vehicle; a future installer owns readiness.
module BlueKalosGlittering
  READY_FILE = "Data/blue-kalos-glittering-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_GLITTERING_V1_READY".freeze
  GRUNT = :BLUE_KALOS_GLITTERING_FLARE
  GRUNT_F = :BLUE_KALOS_GLITTERING_FLARE_F
  FOSSILS = [:JAWFOSSIL, :SAILFOSSIL].freeze

  def self.flags
    return nil unless defined?(BlueKalosAmbrette)
    BlueKalosAmbrette.flags
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.ambrette_guide
    return false unless flags
    pbMessage(_INTL("O laboratório fica perto do aquário. A trilha leste, pela Rota 9, leva à Caverna Cintilante."))
    true
  end

  def self.ranger
    return false unless flags && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Guarda: Quer recuperar seus Pokémon antes da caverna?"))
    $player.heal_party
    pbMessage(_INTL("Guarda: Siga pelo centro da galeria para chegar à escavação. Para voltar a Ambrette, saia pela Rota 9."))
    true
  end

  def self.deep_open?
    local = flags
    !!(local && local["glittering_flare_entrance"] == true)
  end

  def self.deep_blocked
    return unless flags
    pbMessage(_INTL("A entrada da escavação está bloqueada. Vença o recruta da Equipe Flare na galeria."))
  end

  def self.battle(stage)
    local = flags
    return false unless local && ready? && BlueKalosOpening.has_partner?
    setting = case stage
              when :entrance then ["glittering_flare_entrance", 1]
              when :lower then ["glittering_flare_lower", 2]
              when :pair then ["glittering_flare_pair", 5]
              end
    return false unless setting
    key, version = setting
    return false if local[key] == true
    if stage != :entrance && local["glittering_flare_entrance"] != true
      deep_blocked
      return false
    end
    if stage == :pair && local["glittering_flare_lower"] != true
      pbMessage(_INTL("A Equipe Flare ainda controla a entrada desta sala."))
      return false
    end
    return false unless $game_temp && $game_temp.battle_rules.empty?
    return false if BattleCreationHelperMethods.skip_battle?
    double = stage == :pair && $player.able_pokemon_count >= 2
    # Two genuine opponent trainers in a double when possible. A player
    # bringing one usable Pokémon faces the same roster as a single
    # sequence, rather than being locked or granted a fake partner win.
    if double
      setBattleRule("double", "nopartner", "cannotLose", "outcome", -1)
    else
      setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    end
    begin
      outcome = if double
                  TrainerBattle.start_core([GRUNT, "Recruta", 3], [GRUNT_F, "Recruta", 4])
                else
                  TrainerBattle.start_core(stage == :lower ? GRUNT_F : GRUNT, "Recruta", version)
                end
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local)
    local[key] = true
    if stage == :pair
      pbMessage(_INTL("Os últimos recrutas recuaram. Fale com o cientista na escavação para escolher um fóssil."))
    end
    true
  end

  def self.scientist
    local = flags
    return false unless local
    required = %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair]
    unless required.all? { |key| local[key] == true }
      pbMessage(_INTL("Cientista: A Equipe Flare ainda está na escavação."))
      return false
    end
    if local.key?("glittering_fossil")
      pbMessage(_INTL("Cientista: Volte pela Rota 9 e leve o fóssil ao laboratório de Ambrette. Deixe uma vaga na equipe para receber o Pokémon."))
      return false
    end
    return false unless FOSSILS.all? { |id| GameData::Item.try_get(id) }
    choices = FOSSILS.map { |id| GameData::Item.get(id).name } << _INTL("Escolher depois")
    option = pbMessage(_INTL("Cientista: Obrigado pela ajuda. Qual fóssil você quer levar?"), choices, -1)
    return false unless option.is_a?(Integer) && option.between?(0, FOSSILS.length - 1)
    fossil = FOSSILS.fetch(option)
    return false unless pbConfirmMessage(_INTL("Escolher {1}?", GameData::Item.get(fossil).name))
    return false unless flags.equal?(local) && !local.key?("glittering_fossil") && pbReceiveItem(fossil)
    local["glittering_fossil"] = fossil.to_s
    true
  end
end
