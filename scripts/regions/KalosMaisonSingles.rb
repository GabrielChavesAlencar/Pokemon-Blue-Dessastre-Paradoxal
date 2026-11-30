# Maison local singles preview: no stock Tower state, BP/prize hooks or roster data.
module BlueKalosMaisonSingles
  READY = "Data/blue-kalos-maison-singles-ready.txt".freeze
  PROFILE = "Data/blue-kalos-maison-singles-profile.json".freeze
  ARRIVAL = "kalos_maison_arrival_v1".freeze
  RUN = "kalos_maison_singles_v1".freeze
  PARTICIPATION = "kalos_maison_native_participation_v1".freeze
  TOKEN = /\A[a-f0-9]{64}\z/
  SYMBOL = /\A[A-Z][A-Z0-9_]*\z/

  def self.local
    BlueKalosKiloudeTrain.progress if defined?(BlueKalosKiloudeTrain)
  end

  def self.arrival_valid?(progress)
    progress && BlueKalosKiloudeTrain.authorized_ticket?(progress)
  end

  def self.confirm_arrival
    progress = local
    return door_blocked unless arrival_valid?(progress)
    record = {"schema" => 1, "station" => "kiloude_tmv_terminal"}
    return false if progress.key?(ARRIVAL) && progress[ARRIVAL] != record
    progress[ARRIVAL] = record
    pbMessage(_INTL("Chegada conferida no terminal. A Maison fica ao norte da praça."))
    true
  end

  def self.admitted?
    progress = local
    !!(arrival_valid?(progress) &&
       progress[ARRIVAL] == {"schema" => 1, "station" => "kiloude_tmv_terminal"})
  end

  def self.door_blocked
    pbMessage(_INTL("Confirme a chegada no terminal de Kiloude com o passe da estação e o registro do Hall. A saída continua livre."))
    false
  end

  def self.city_sign
    pbMessage(_INTL("Battle Maison ao norte. Para voltar, vá ao terminal ao sul."))
  end

  def self.read_profile
    return nil unless File.file?(READY) && File.file?(PROFILE) &&
                      !File.symlink?(READY) && !File.symlink?(PROFILE) &&
                      File.size(READY) <= 128 && File.size(PROFILE) <= 65_536
    checksum = File.read(READY).strip
    return nil unless TOKEN.match?(checksum)
    require "json"
    require "digest"
    raw = File.binread(PROFILE)
    return nil unless Digest::SHA256.hexdigest(raw) == checksum
    data = JSON.parse(raw)
    return nil unless data.is_a?(Hash) && data["schema"] == 1 && data["region"] == "KALOS" &&
                      data["format"] == "SINGLES_FIRST_STAGE" && data["source_ref"].is_a?(String) &&
                      TOKEN.match?(data["source_sha256"].to_s)
    list, rounds = data.values_at("allowed_species", "rounds")
    return nil unless list.is_a?(Array) && !list.empty? && list.uniq.length == list.length &&
                      list.all? { |s| s.is_a?(String) && SYMBOL.match?(s) && GameData::Species.try_get(s.to_sym) } &&
                      rounds.is_a?(Array) && rounds.length.between?(1, 19) &&
                      rounds.all? { |r| r.is_a?(Hash) && r["roster"].is_a?(Array) && r["roster"].length == 3 }
    [data, checksum]
  rescue IOError, SystemCallError, LoadError, ArgumentError
    nil
  rescue StandardError => e
    # Do not accept malformed JSON when the optional profile is absent/bad.
    return nil if defined?(JSON::ParserError) && e.is_a?(JSON::ParserError)
    raise
  end

  def self.engine_ready?
    defined?(Battle) && defined?(ItemClause) && defined?(SpeciesClause) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      BattleCreationHelperMethods.respond_to?(:create_battle_scene) &&
      defined?(GameData::Trainer) && defined?(GameData::Species) &&
      $player && $player.respond_to?(:party=) && $game_temp && $game_temp.battle_rules.empty?
  end

  def self.valid_team?(team, profile)
    team.is_a?(Array) && team.length == 3 && SpeciesClause.new.isValid?(team) &&
      ItemClause.new.isValid?(team) && team.all? do |mon|
        mon && !mon.egg? && !mon.fainted? && mon.level == 50 &&
          profile["allowed_species"].include?(mon.species.to_s)
      end
  end

  def self.signature(team)
    team.map do |mon|
      {"species" => mon.species.to_s, "level" => mon.level, "form" => mon.form_simple,
       "item" => mon.item_id&.to_s, "nature" => mon.nature_id.to_s,
       "ability" => mon.ability_id.to_s, "moves" => mon.moves.map { |m| m.id.to_s },
       "iv" => mon.iv.transform_keys(&:to_s), "ev" => mon.ev.transform_keys(&:to_s)}
    end
  end

  def self.opponent(round, profile)
    type, name, version = round.values_at("type", "name", "version")
    return nil unless type.is_a?(String) && SYMBOL.match?(type) &&
                      type.start_with?("BLUE_KALOS_MAISON_") &&
                      name.is_a?(String) && !name.empty? &&
                      version.is_a?(Integer) && version >= 0
    data = GameData::Trainer.try_get(type.to_sym, name, version)
    return nil unless data && data.trainer_type == type.to_sym && data.version == version &&
                      data.items.empty? && data.pokemon.length == 3 &&
                      data.pokemon.all? { |mon| mon[:moves].is_a?(Array) && mon[:moves].length == 4 }
    trainer = data.to_trainer
    return nil unless valid_team?(trainer.party, profile) && signature(trainer.party) == round["roster"]
    trainer
  rescue ArgumentError, KeyError
    nil
  end

  def self.status(progress, profile_hash)
    return nil unless progress.key?(RUN)
    record = progress[RUN]
    return :hold unless record.is_a?(Hash) && record["schema"] == 1 &&
                        record["profile"] == profile_hash &&
                        record["wins"].is_a?(Integer) && record["wins"].between?(0, 19) &&
                        record["best"].is_a?(Integer) && record["best"].between?(record["wins"], 19)
    record
  end

  # This separate receipt is never reconstructed from an earlier streak,
  # visit, course entry, or abandon. A same-profile native win OR loss counts.
  def self.participation_receipt(progress, bundle)
    record = progress[PARTICIPATION]
    return nil unless record.is_a?(Hash) && record["schema"] == 1 &&
                      record["source"] == "native_maison_singles" &&
                      record["profile"] == bundle.last &&
                      [1, 2].include?(record["native_decision"]) &&
                      record["round"].is_a?(Integer) &&
                      record["round"].between?(1, bundle.first["rounds"].length)
    record
  end

  def self.native_participation_proof(progress)
    return nil unless admitted? && local.equal?(progress)
    bundle = read_profile
    return nil unless bundle && status(progress, bundle.last).is_a?(Hash)
    participation_receipt(progress, bundle)
  end

  def self.record_participation(progress, bundle, round, decision)
    return unless [1, 2].include?(decision) &&
                  round.between?(1, bundle.first["rounds"].length)
    # The first receipt is archival; never overwrite it, even if it is
    # malformed or from an older profile. Such migrations need real evidence.
    return if progress.key?(PARTICIPATION)
    progress[PARTICIPATION] = {"schema" => 1, "source" => "native_maison_singles",
                               "profile" => bundle.last, "round" => round,
                               "native_decision" => decision}
  end

  def self.native_decision(trainer, team)
    return nil unless engine_ready? && !BattleCreationHelperMethods.skip_battle?
    shadow = $player.clone
    shadow.party = team.map(&:clone)
    shadow.party.each(&:heal)
    scene = BattleCreationHelperMethods.create_battle_scene
    battle = Battle.new(scene, shadow.party, trainer.party, shadow, trainer)
    battle.setBattleMode("single")
    battle.internalBattle = false
    battle.expGain = false
    battle.moneyGain = false
    battle.disablePokeBalls = true
    battle.canLose = true
    # Same native scene/decision as organized battles; no stock Tower records,
    # global outcome variable, direct party mutation, or prizes are touched.
    decision = 0
    pbBattleAnimation(pbGetTrainerBattleBGM(trainer)) do
      pbSceneStandby { decision = battle.pbStartBattle }
    end
    Input.update
    decision
  end

  def self.rules
    pbMessage(_INTL("Individual: três Pokémon aptos no nível 50, sem espécie ou item repetido. Este recorte exige elencos autorizados e não concede pontos ou prêmios."))
  end

  def self.play
    return door_blocked unless admitted?
    return false if @meeting || !engine_ready?
    installed = read_profile
    unless installed
      pbMessage(_INTL("Ainda não há um elenco autorizado para iniciar a série. A saída está livre."))
      return false
    end
    profile, digest = installed
    progress = local
    previous = status(progress, digest)
    return false if previous == :hold
    wins = previous ? previous["wins"] : 0
    if wins >= profile["rounds"].length
      if participation_receipt(progress, installed)
        pbMessage(_INTL("As rodadas deste recorte terminaram. A fase avançada não está liberada."))
      elsif !progress.key?(PARTICIPATION)
        pbMessage(_INTL("Este recorde é anterior ao registro de participação. Você pode reiniciar a série e disputar uma rodada sem perder seu recorde."))
      else
        pbMessage(_INTL("O registro de participação não confere com este perfil. Ele não será sobrescrito."))
      end
      return false
    end
    team = $player.party
    unless valid_team?(team, profile)
      rules
      return false
    end
    enrolled = team.dup
    enrolled_signature = signature(enrolled)
    identity = enrolled.map(&:personalID)
    return false if identity.uniq.length != 3 || (wins > 0 && previous["team"] != [identity, enrolled_signature])
    return false unless pbConfirmMessage(_INTL("Começar a rodada {1} da série individual?", wins + 1))
    return false unless admitted? && local.equal?(progress) && status(progress, digest).equal?(previous) &&
                        read_profile&.last == digest && $player.party == enrolled &&
                        valid_team?(enrolled, profile) && signature(enrolled) == enrolled_signature
    trainer = opponent(profile["rounds"][wins], profile)
    unless trainer
      pbMessage(_INTL("O elenco da rodada não confere com o catálogo. A série não foi alterada."))
      return false
    end
    @meeting = true
    begin
      decision = native_decision(trainer, enrolled)
    ensure
      @meeting = false
    end
    return false unless admitted? && local.equal?(progress) && status(progress, digest).equal?(previous) &&
                        read_profile&.last == digest
    best = previous ? previous["best"] : 0
    if decision == 1
      progress[RUN] = {"schema" => 1, "profile" => digest, "wins" => wins + 1,
                       "best" => [best, wins + 1].max, "team" => [identity, enrolled_signature]}
      record_participation(progress, installed, wins + 1, decision)
      return true
    end
    if [2, 3, 5].include?(decision)
      progress[RUN] = {"schema" => 1, "profile" => digest, "wins" => 0,
                       "best" => best, "team" => nil}
      record_participation(progress, installed, wins + 1, decision) if decision == 2
    end
    false
  end

  def self.abandon
    return false unless admitted? && !@meeting
    installed = read_profile
    return false unless installed
    progress = local
    previous = status(progress, installed.last)
    return false unless previous.is_a?(Hash) && previous["wins"] > 0
    return false unless pbConfirmMessage(_INTL("Encerrar esta sequência sem alterar o melhor resultado?"))
    return false unless admitted? && local.equal?(progress) && status(progress, installed.last).equal?(previous)
    progress[RUN] = previous.merge("wins" => 0, "team" => nil)
    true
  end
end
