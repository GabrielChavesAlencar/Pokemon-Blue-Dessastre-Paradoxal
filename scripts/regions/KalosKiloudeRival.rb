# Postgame rematch hook for reviewed native rosters. No reward or Mega upgrade.
module BlueKalosKiloudeRival
  READY = "Data/blue-kalos-kiloude-rival-ready.txt".freeze
  PROFILE = "Data/blue-kalos-kiloude-rival-profile.json".freeze
  TYPE_M = :BLUE_KALOS_KILOUDE_RIVAL_M
  TYPE_F = :BLUE_KALOS_KILOUDE_RIVAL_F
  TOKEN = /\A[a-f0-9]{64}\z/
  STARTER = {"CHESPIN" => 0, "FENNEKIN" => 1, "FROAKIE" => 2}.freeze
  RECEIPT = "kalos_kiloude_rival_v1".freeze
  POND_EVENT = [5064, 6501, "KALOS_KILOUDE_RIVAL", 16, 7].freeze

  def self.local
    BlueKalosMaisonSingles.local if defined?(BlueKalosMaisonSingles)
  end

  def self.identity(progress)
    return nil unless progress && $player && $player.respond_to?(:female?)
    state = BlueKalosOpening.regional_state if defined?(BlueKalosOpening)
    return nil unless state && state["initial"] == "KALOS" && state["kalos_opening"].equal?(progress)
    version = STARTER[progress["starter"]]
    return nil if version.nil?
    role = $player.female? ? [TYPE_M, "Calem"] : [TYPE_F, "Serena"]
    role + [version]
  end

  def self.eligible?
    progress = local
    !!(identity(progress) && BlueKalosMaisonSingles.native_participation_proof(progress))
  end

  def self.door_blocked
    pbMessage(_INTL("A trilha da lagoa aguarda a chegada conferida, o registro do Hall e ao menos uma batalha real concluída na Maison, com vitória ou derrota."))
    false
  end

  def self.notice
    pbMessage(_INTL("A margem da lagoa é tranquila. A saída para a praça fica ao sul."))
  end

  def self.read_profile
    return nil unless File.file?(READY) && File.file?(PROFILE) &&
                      !File.symlink?(READY) && !File.symlink?(PROFILE) &&
                      File.size(READY) <= 128 && File.size(PROFILE) <= 65_536
    expected = File.read(READY).strip
    return nil unless TOKEN.match?(expected)
    require "json"
    require "digest"
    raw = File.binread(PROFILE)
    return nil unless Digest::SHA256.hexdigest(raw) == expected
    data = JSON.parse(raw)
    return nil unless data.is_a?(Hash) && data["schema"] == 1 &&
                      data["region"] == "KALOS" && data["event"] == "KILOUDE_RIVAL" &&
                      data["source_ref"].is_a?(String) && !data["source_ref"].empty? &&
                      TOKEN.match?(data["source_sha256"].to_s) && data["variants"].is_a?(Hash)
    [data["variants"], expected]
  rescue ArgumentError, IOError, SystemCallError, LoadError
    nil
  rescue StandardError => e
    return nil if defined?(JSON::ParserError) && e.is_a?(JSON::ParserError)
    raise
  end

  def self.native_team?(roles, variants)
    return false unless defined?(GameData::Trainer)
    kind, name, version = roles
    spec = variants["#{name}:#{version}"]
    return false unless spec.is_a?(Hash) && spec["type"] == kind.to_s &&
                        spec["name"] == name && spec["version"] == version &&
                        spec["roster"].is_a?(Array) && spec["roster"].length == 5
    data = GameData::Trainer.try_get(kind, name, version)
    return false unless data && data.trainer_type == kind && data.name == name &&
                        data.version == version && data.pokemon.length == 5 &&
                        data.items.empty? && data.pokemon.all? { |mon|
                          mon[:moves].is_a?(Array) && mon[:moves].length == 4
                        }
    trainer = data.to_trainer
    trainer.name == name && BlueKalosMaisonSingles.signature(trainer.party) == spec["roster"]
  rescue ArgumentError, KeyError
    false
  end

  def self.native_result(roles)
    return nil unless defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                      BlueKalosOpening.has_partner? && $game_temp &&
                      $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    # canLose preserves the geographic island. Explicitly no money or EXP.
    setBattleRule("single", "nopartner", "canLose", "nomoney", "noexp", "outcome", -1)
    begin
      TrainerBattle.start_core(*roles)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
  end

  # Narrative only; this does not grant, flag, or prove the sundial upgrade.
  def self.relay_sycamore(progress, roles, receipt)
    return false unless local.equal?(progress) && identity(progress) == roles &&
                        progress[RECEIPT].equal?(receipt) && receipt.is_a?(Hash) &&
                        receipt["schema"] == 1 && receipt["native_decision"] == 1 &&
                        receipt["name"] == roles[1] && receipt["starter"] == progress["starter"]
    participation = BlueKalosMaisonSingles.native_participation_proof(progress)
    profile = read_profile
    return false unless participation && profile &&
                        receipt["maison_profile"] == participation["profile"] &&
                        receipt["rival_profile"] == profile.last
    pbMessage(_INTL("{1}: O professor Sycamore pediu para você encontrá-lo junto ao relógio solar de Anistar.", roles[1]))
    true
  end

  def self.challenge_contact?(map, actor, player, npc)
    return false unless map && $game_map.equal?(map) && actor && $game_player.equal?(actor) &&
                        player && $player.equal?(player) && npc && actor.respond_to?(:pbFacingEvent)
    id, slot, name, x, y = POND_EVENT
    events = map.events if map.respond_to?(:events)
    !!(map.map_id == id && events.is_a?(Hash) && events[slot].equal?(npc) &&
       npc.id == slot && npc.map_id == id && npc.name == name && [npc.x, npc.y] == [x, y] &&
       actor.pbFacingEvent(true).equal?(npc))
  end

  def self.same_evidence?(progress, roles, maison, profile, contact)
    return false unless challenge_contact?(*contact) && local.equal?(progress) &&
                        identity(progress) == roles && !progress.key?(RECEIPT) &&
                        BlueKalosMaisonSingles.native_participation_proof(progress).equal?(maison)
    live = read_profile
    !!(live && live.last == profile.last && native_team?(roles, live.first))
  end

  def self.challenge
    return false if @meeting
    map, actor, player = $game_map, $game_player, $player
    events = map.events if map && map.respond_to?(:events)
    npc = events[POND_EVENT[1]] if events.is_a?(Hash)
    contact = [map, actor, player, npc]
    return false unless challenge_contact?(*contact)
    return door_blocked unless eligible?
    progress = local
    roles = identity(progress)
    previous = progress[RECEIPT]
    if progress.key?(RECEIPT)
      if previous.is_a?(Hash) && previous["schema"] == 1 && previous["native_decision"] == 1 &&
         previous["name"] == roles[1] && previous["starter"] == progress["starter"] &&
         TOKEN.match?(previous["rival_profile"].to_s) && TOKEN.match?(previous["maison_profile"].to_s)
        unless relay_sycamore(progress, roles, previous)
          pbMessage(_INTL("{1}: Nosso duelo está no registro, mas não consigo confirmar o recado agora.", roles[1]))
        end
      else
        pbMessage(_INTL("O registro anterior não confere. Ele não será sobrescrito. A saída está livre."))
      end
      return false
    end
    maison = BlueKalosMaisonSingles.native_participation_proof(progress)
    profile = read_profile
    unless maison && profile && native_team?(roles, profile.first)
      pbMessage(_INTL("O elenco autorizado deste rival ainda não está disponível. Nenhuma vitória foi registrada."))
      return false
    end
    @meeting = true
    begin
      return false unless pbConfirmMessage(_INTL("{1}: Vamos disputar outro duelo?", roles[1]))
      return false unless same_evidence?(progress, roles, maison, profile, contact)
      decision = native_result(roles)
      # A native win with a replaced roster or station context is not a
      # usable archive receipt. Leave the slot available for a valid rematch.
      return false unless decision == 1 && same_evidence?(progress, roles, maison, profile, contact)
      progress[RECEIPT] = {"schema" => 1, "name" => roles[1], "starter" => progress["starter"],
                           "native_decision" => 1, "maison_profile" => maison["profile"],
                           "rival_profile" => profile.last}
      pbMessage(_INTL("{1}: Boa batalha! Sua vitória ficou registrada em Kiloude.", roles[1]))
      relay_sycamore(progress, roles, progress[RECEIPT])
      true
    ensure
      @meeting = false
    end
  end

  private_class_method :challenge_contact?, :same_evidence?
end
