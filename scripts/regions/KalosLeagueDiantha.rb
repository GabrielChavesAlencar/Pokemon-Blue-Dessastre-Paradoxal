# Native Mega candidate and real Diantha result; no Hall or champion award.
module BlueKalosLeagueDiantha
  READY_FILE = "Data/blue-kalos-league-diantha-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LEAGUE_DIANTHA_V1_READY".freeze
  TYPE = :BLUE_KALOS_CHAMPION_DIANTHA
  NAME = "Diantha".freeze
  RECEIPT = "diantha_native_win".freeze
  PARTY_PROOF = "diantha_victory_party_v1".freeze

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

  def self.team_from(trainer)
    return nil unless trainer && trainer.party.is_a?(Array)
    team = trainer.party.reject { |mon| !mon || mon.egg? }.map do |mon|
      {"species" => mon.species.to_s, "form" => mon.form, "level" => mon.level}
    end
    team_valid?(team) ? team : nil
  end

  def self.team_valid?(team)
    return false unless team.is_a?(Array) && team.length.between?(1, Settings::MAX_PARTY_SIZE)
    team.all? do |row|
      next false unless row.is_a?(Hash) && row["species"].is_a?(String) &&
                        row["species"].match?(/\A[A-Z][A-Z0-9_]*\z/) &&
                        row["form"].is_a?(Integer) && row["form"] >= 0 &&
                        row["level"].is_a?(Integer) && row["level"] > 0
      !!GameData::Species.try_get(row["species"])
    end
  end

  def self.battle
    return blocked unless arena_open?
    local = BlueKalosLeagueEntry.flags
    record = BlueKalosLeagueEntry.attempt(local)
    return false unless local && record
    prior_win = record[RECEIPT] == true
    legacy_rematch = prior_win && !team_valid?(record[PARTY_PROOF]) && defined?(BlueKalosLeagueHall) &&
                     BlueKalosLeagueHall.ready?
    if prior_win && !legacy_rematch
      pbMessage(_INTL("Diantha: Nossa batalha desta tentativa terminou. A saída está livre."))
      return false
    end
    unless mega_configured?
      pbMessage(_INTL("Este duelo não pode começar sem a configuração nativa da Mega Evolução de Gardevoir. A saída continua livre."))
      return false
    end
    prompt = if legacy_rematch
               _INTL("Sua vitória antiga não tem a equipe registrada. Repetir o duelo para registrar a equipe? Uma derrota encerra a tentativa.")
             else
               _INTL("Diantha: Está pronto para o nosso duelo?")
             end
    return false unless pbConfirmMessage(prompt) &&
                        BlueKalosLeagueEntry.flags.equal?(local) &&
                        BlueKalosLeagueEntry.attempt(local).equal?(record) && arena_open? && mega_configured?
    trainer = $player
    team = team_from(trainer)
    decision = BlueKalosLeagueEntry.native_result(TYPE, NAME)
    return false unless BlueKalosLeagueEntry.flags.equal?(local) &&
                        BlueKalosLeagueEntry.attempt(local).equal?(record) && arena_open?
    if decision == 1
      record[RECEIPT] = true
      record[PARTY_PROOF] = team if team && $player.equal?(trainer)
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
