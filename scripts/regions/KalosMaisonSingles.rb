# Maison local singles preview: no stock Tower state, BP/prize hooks or roster data.
module BlueKalosMaisonSingles
  READY = "Data/blue-kalos-maison-singles-ready.txt".freeze
  PROFILE = "Data/blue-kalos-maison-singles-profile.json".freeze
  ARRIVAL = "kalos_maison_arrival_v1".freeze
  DESK = [5047, 6401, "KALOS_MAISON_TRAIN_ARRIVAL", 14, 10].freeze
  LEGACY_ARRIVAL = {"schema" => 1, "station" => "kiloude_tmv_terminal"}.freeze
  PHYSICAL_ARRIVAL = {"schema" => 2, "station" => "kiloude_tmv_terminal",
                      "map" => DESK[0], "event" => DESK[1]}.freeze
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
    map, actor = $game_map, $game_player
    id, slot, name, x, y = DESK
    return false unless map && map.map_id == id && map.respond_to?(:events) &&
                        map.events.is_a?(Hash) && actor && actor.respond_to?(:pbFacingEvent)
    desk = map.events[slot]
    return false unless desk && desk.id == slot && desk.map_id == id &&
                        desk.name == name && [desk.x, desk.y] == [x, y] &&
                        actor.pbFacingEvent(true).equal?(desk)
    progress = local
    return door_blocked unless arrival_valid?(progress)
    if progress.key?(ARRIVAL)
      existing = progress[ARRIVAL]
      return false unless existing == PHYSICAL_ARRIVAL || existing == LEGACY_ARRIVAL
    end
    # Old receipts predate the terminal contact check. Renew only the exact
    # legacy shape, at the authored desk, without resetting a Maison streak.
    progress[ARRIVAL] = PHYSICAL_ARRIVAL.dup unless progress[ARRIVAL] == PHYSICAL_ARRIVAL
    pbMessage(_INTL("Chegada conferida no terminal. A Maison fica ao norte da praça."))
    true
  end

  def self.admitted?
    progress = local
    !!(arrival_valid?(progress) && progress[ARRIVAL] == PHYSICAL_ARRIVAL)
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
      defined?(PokemonRuleSet) && defined?(PokemonParty_Scene) && defined?(PokemonPartyScreen) &&
      PokemonPartyScreen.method_defined?(:pbPokemonMultipleEntryScreenEx) &&
      defined?(CappedLevelAdjustment) && CappedLevelAdjustment.method_defined?(:adjustLevels) &&
      $player && $player.respond_to?(:party=) && $game_temp && $game_temp.battle_rules.empty?
  end

  def self.eligible_member?(mon, allowed_species)
    mon && !mon.egg? && !mon.fainted? && mon.level.is_a?(Integer) && mon.level > 0 &&
      mon.item_id != :SOULDEW && allowed_species.include?(mon.species.to_s)
  end

  def self.valid_team?(team, profile, fixed_level: false)
    team.is_a?(Array) && team.length == 3 && team.all? { |mon|
      eligible_member?(mon, profile["allowed_species"]) && (!fixed_level || mon.level == 50)
    } && SpeciesClause.new.isValid?(team) && ItemClause.new.isValid?(team)
  end

  class EntryPermission
    def initialize(allowed_species)
      @allowed_species = allowed_species
    end

    def isValid?(pokemon)
      BlueKalosMaisonSingles.eligible_member?(pokemon, @allowed_species)
    end
  end

  def self.choose_team(party, profile)
    return nil unless party.is_a?(Array) && party.length >= 3
    ruleset = PokemonRuleSet.new
    ruleset.setNumber(3)
    ruleset.addPokemonRule(EntryPermission.new(profile["allowed_species"]))
    ruleset.addTeamRule(SpeciesClause.new)
    ruleset.addTeamRule(ItemClause.new)
    unless ruleset.hasValidTeam?(party)
      rules
      return nil
    end
    # The summary/selection UI sees independent Pokémon, not live party
    # objects. Translate the chosen order back by object identity only.
    pairs = party.map { |original| [original, original&.clone] }
    return nil if pairs.any? { |original, copy| original && original.equal?(copy) }
    entered = nil
    pbFadeOutIn do
      ui = PokemonPartyScreen.new(PokemonParty_Scene.new, pairs.map(&:last))
      entered = ui.pbPokemonMultipleEntryScreenEx(ruleset)
    end
    return nil unless entered.is_a?(Array) && entered.length == 3
    entered.map do |chosen|
      match = pairs.find { |_, copy| chosen && copy.equal?(chosen) }
      match && match.first
    end
  end

  def self.restore_team(party, profile, previous)
    return nil unless party.is_a?(Array) && previous.is_a?(Hash)
    enrolled = previous["team"]
    return nil unless enrolled.is_a?(Array) && enrolled.length == 2
    ids, proof = enrolled
    return nil unless ids.is_a?(Array) && ids.length == 3 && ids.uniq.length == 3
    team = ids.map do |id|
      matches = party.select { |mon| mon && mon.personalID == id }
      matches.first if matches.length == 1
    end
    return nil unless valid_team?(team, profile) && signature(team) == proof
    team
  end

  def self.match_contact?(map, actor, player)
    return false unless map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player)
    events = map.events
    marker = events[6401] if events.is_a?(Hash)
    !!(marker && marker.id == 6401 && marker.name == "KALOS_MAISON_SINGLES_MATCH" &&
       marker.map_id == map.map_id && [marker.x, marker.y] == [12, 6] &&
       actor.pbFacingEvent(true).equal?(marker))
  end

  def self.enrollment_current?(progress, digest, previous, team, proof, party, map, actor, player)
    admitted? && local.equal?(progress) && status(progress, digest).equal?(previous) &&
      read_profile&.last == digest && match_contact?(map, actor, player) &&
      player.party.equal?(party) && team.all? { |chosen| party.any? { |mon| mon.equal?(chosen) } } &&
      signature(team) == proof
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
    return nil unless valid_team?(trainer.party, profile, fixed_level: true) && signature(trainer.party) == round["roster"]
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
    return nil if shadow.equal?($player)
    copied = team.map(&:clone)
    return nil if copied.any? { |copy| team.any? { |original| original.equal?(copy) } }
    shadow.party = copied
    # Stock cap: never raises levels below 50. Only temporary parties are used.
    CappedLevelAdjustment.new(50).adjustLevels(shadow.party, trainer.party)
    shadow.party.each(&:heal)
    scene = BattleCreationHelperMethods.create_battle_scene
    battle = Battle.new(scene, shadow.party, trainer.party, shadow, trainer)
    battle.setBattleMode("single")
    battle.internalBattle = false
    battle.expGain = false
    battle.moneyGain = false
    battle.disablePokeBalls = true
    battle.canLose = true
    battle.canRun = false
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
    pbMessage(_INTL("Individual: escolha três Pokémon aptos da equipe. Níveis acima de 50 baixam só durante o duelo. Não entram espécies ou itens repetidos, nem Soul Dew. Este recorte exige elencos autorizados e não concede pontos ou prêmios."))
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
    map, actor, player = $game_map, $game_player, $player
    return false unless match_contact?(map, actor, player)
    party = player.party
    @meeting = true
    begin
      enrolled = wins > 0 ? restore_team(party, profile, previous) : choose_team(party, profile)
      unless valid_team?(enrolled, profile)
        pbMessage(_INTL("Recoloque na equipe os três Pokémon inscritos, sem mudar seus dados, ou encerre a série.")) if wins > 0
        return false
      end
      enrolled_signature = signature(enrolled)
      identity = enrolled.map(&:personalID)
      return false if identity.uniq.length != 3
      return false unless enrollment_current?(progress, digest, previous, enrolled, enrolled_signature, party, map, actor, player) &&
                          pbConfirmMessage(_INTL("Começar a rodada {1} da série individual?", wins + 1)) &&
                          enrollment_current?(progress, digest, previous, enrolled, enrolled_signature, party, map, actor, player) &&
                          valid_team?(enrolled, profile)
      trainer = opponent(profile["rounds"][wins], profile)
      unless trainer
        pbMessage(_INTL("O elenco da rodada não confere com o catálogo. A série não foi alterada."))
        return false
      end
      return false unless enrollment_current?(progress, digest, previous, enrolled, enrolled_signature, party, map, actor, player)
      decision = native_decision(trainer, enrolled)
      return false unless enrollment_current?(progress, digest, previous, enrolled, enrolled_signature, party, map, actor, player)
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
    ensure
      @meeting = false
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
