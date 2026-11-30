# Native Mega candidate and real Diantha result; no Hall or champion award.
module BlueKalosLeagueDiantha
  READY_FILE = "Data/blue-kalos-league-diantha-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LEAGUE_DIANTHA_V1_READY".freeze
  TYPE = :BLUE_KALOS_CHAMPION_DIANTHA
  NAME = "Diantha".freeze
  RECEIPT = "diantha_native_win".freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.arena_open?
    !!(ready? && defined?(BlueKalosLeagueWings) && BlueKalosLeagueWings.all_rooms_clear?)
  end

  def self.diantha_won?
    return false unless arena_open?
    record = BlueKalosLeagueEntry.attempt
    !!(record && record[RECEIPT] == true)
  end

  def self.blocked
    return unless defined?(BlueKalosLeagueEntry) && BlueKalosLeagueEntry.flags
    pbMessage(_INTL("A arena só abre após as quatro vitórias na mesma tentativa ativa."))
  end

  def self.notice
    return unless defined?(BlueKalosLeagueWings)
    if diantha_won?
      pbMessage(_INTL("Você venceu Diantha nesta tentativa. A recepção continua com saída livre ao sul."))
    elsif arena_open?
      pbMessage(_INTL("As quatro câmaras foram vencidas. A arena de Diantha fica ao norte."))
    else
      BlueKalosLeagueWings.notice
    end
  end

  def self.return_post
    return unless defined?(BlueKalosLeagueEntry) && BlueKalosLeagueEntry.flags
    pbMessage(_INTL("A passagem ao sul retorna ao vestíbulo a qualquer momento."))
  end

  # Verify the compiled trainer and native prerequisites, never force a
  # form or edit the global Mega switch. The stock AI owns the transformation.
  def self.mega_configured?
    return false unless defined?(Battle) && Battle.method_defined?(:pbCanMegaEvolve?) &&
                        Battle.method_defined?(:pbMegaEvolve) && defined?(Battle::AI) &&
                        (Battle::AI.method_defined?(:pbEnemyShouldMegaEvolve?) ||
                         Battle::AI.private_method_defined?(:pbEnemyShouldMegaEvolve?)) &&
                        defined?(Settings::NO_MEGA_EVOLUTION) && $game_switches &&
                        !$game_switches[Settings::NO_MEGA_EVOLUTION] && $player &&
                        defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:try_get) &&
                        GameData::Species.try_get(:GARDEVOIR) && GameData::Item.try_get(:GARDEVOIRITE)
    ring = GameData::Item.try_get(:MEGARING)
    return false unless ring && ring.has_flag?("MegaRing")
    data = GameData::Trainer.try_get(TYPE, NAME, 0)
    return false unless data && data.items.include?(:MEGARING) && data.pokemon.length == 6
    candidate = data.pokemon.last
    return false unless candidate && candidate[:species] == :GARDEVOIR && candidate[:level] == 68 &&
                        candidate[:item] == :GARDEVOIRITE && [nil, 0].include?(candidate[:form])
    probe = Pokemon.new(:GARDEVOIR, 68, $player, false)
    probe.item = :GARDEVOIRITE
    probe.respond_to?(:hasMegaForm?) && probe.hasMegaForm?
  end

  def self.battle
    return blocked unless arena_open?
    local = BlueKalosLeagueEntry.flags
    record = BlueKalosLeagueEntry.attempt(local)
    return false unless local && record
    if record[RECEIPT] == true
      pbMessage(_INTL("Diantha: Nossa batalha desta tentativa terminou. A saída está livre."))
      return false
    end
    unless mega_configured?
      pbMessage(_INTL("Este duelo não pode começar sem a configuração nativa da Mega Evolução de Gardevoir. A saída continua livre."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Diantha: Está pronto para o nosso duelo?")) &&
                        BlueKalosLeagueEntry.flags.equal?(local) &&
                        BlueKalosLeagueEntry.attempt(local).equal?(record) && arena_open? && mega_configured?
    decision = BlueKalosLeagueEntry.native_result(TYPE, NAME)
    return false unless BlueKalosLeagueEntry.flags.equal?(local) &&
                        BlueKalosLeagueEntry.attempt(local).equal?(record) && arena_open?
    if decision == 1
      record[RECEIPT] = true
      pbMessage(_INTL("Diantha: Você venceu o nosso duelo. Pode voltar ao vestíbulo."))
      return true
    end
    if [2, 3, 5].include?(decision)
      BlueKalosLeagueEntry.replace_attempt(local, "failed")
      pbMessage(_INTL("A tentativa terminou. Saia pelo sul, cuide da equipe e registre uma nova no balcão."))
    end
    false
  end
end
