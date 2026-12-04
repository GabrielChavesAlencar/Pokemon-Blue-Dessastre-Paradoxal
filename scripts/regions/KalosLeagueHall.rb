# Local archive; never calls the global Hall of Fame or credits.
module BlueKalosLeagueHall
  READY_FILE = "Data/blue-kalos-league-hall-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LEAGUE_HALL_V1_READY".freeze
  ARCHIVE = "kalos_local_hall_v1".freeze
  ATTACHMENT = "kalos_hall_this_attempt".freeze
  SOURCE = "same_attempt_native_diantha".freeze
  HALL_EVENT = [5401, "KALOS_HALL_REGISTER", 11, 9].freeze
  AZ_EVENT = [5401, "KALOS_EPILOGUE_AZ", 13, 7].freeze

  def self.flags
    BlueKalosLeagueEntry.flags if defined?(BlueKalosLeagueEntry)
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.proven_run(local = flags)
    return nil unless local && ready? && defined?(BlueKalosLeagueDiantha) &&
                      BlueKalosLeagueDiantha.diantha_won?
    attempt = BlueKalosLeagueEntry.attempt(local)
    return nil unless attempt && BlueKalosLeagueDiantha.team_valid?(attempt[BlueKalosLeagueDiantha::PARTY_PROOF])
    attempt
  end

  def self.hall_open?
    !!proven_run
  end

  def self.archive(local = flags)
    return nil unless local && defined?(BlueKalosLeagueDiantha)
    data = local[ARCHIVE]
    return nil unless data.is_a?(Hash) && data["schema"] == 1 && data["source"] == SOURCE &&
                      [false, true].include?(data["az_native_win"]) &&
                      BlueKalosLeagueDiantha.team_valid?(data["party"])
    data
  end

  def self.az_open?
    local = flags
    proof = proven_run(local)
    !!(proof && proof[ATTACHMENT] == true && archive(local))
  end

  # Stable regional-save fact, deliberately not a campaign unlock.
  def self.postgame_local?
    data = archive
    !!(data && data["az_native_win"] == true)
  end

  def self.memorial_open?
    !!(az_open? && postgame_local?)
  end

  def self.hall_blocked
    return unless flags
    pbMessage(_INTL("O Hall exige a vitória sobre Diantha nesta tentativa e a equipe real do duelo. Se seu registro é antigo, fale com Diantha."))
  end

  def self.az_blocked
    return unless flags
    pbMessage(_INTL("Registre a passagem pelo Hall no balcão antes de seguir para o pátio."))
  end

  def self.memorial_blocked
    return unless flags
    pbMessage(_INTL("A porta do memorial abre depois de vencer o duelo com AZ."))
  end

  def self.authored_contact?(spec, map, actor, player)
    return false unless map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = spec
    event = events[id]
    !!(event && event.id == id && event.name == name && event.map_id == map.map_id &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.archive_party(attempt)
    attempt[BlueKalosLeagueDiantha::PARTY_PROOF].map do |row|
      {"species" => row.fetch("species").dup, "form" => row.fetch("form"), "level" => row.fetch("level")}
    end
  end

  def self.register
    return false if @hall_register_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    attempt = proven_run(local)
    return hall_blocked unless attempt
    return false unless authored_contact?(HALL_EVENT, map, actor, player)
    previous = archive(local)
    if previous && attempt[ATTACHMENT] == true
      pbMessage(_INTL("Sua passagem já está registrada para esta tentativa. A saída ao sul continua livre."))
      return false
    end
    if local.key?(ARCHIVE) && !previous
      pbMessage(_INTL("O registro local não pôde ser lido. Ele não será sobrescrito; a saída está livre."))
      return false
    end
    prompt = if previous
               _INTL("Vincular esta vitória ao arquivo do Hall sem alterar seu registro original?")
             else
               _INTL("Registrar no Hall regional a equipe que começou o duelo vencido contra Diantha?")
             end
    original_party = archive_party(attempt)
    @hall_register_active = true
    begin
      return false unless pbConfirmMessage(prompt) && flags.equal?(local) &&
                          proven_run(local).equal?(attempt) && authored_contact?(HALL_EVENT, map, actor, player) &&
                          archive_party(attempt) == original_party
      unchanged = previous ? archive(local).equal?(previous) : !local.key?(ARCHIVE)
      return false unless unchanged
      unless previous
        local[ARCHIVE] = {"schema" => 1, "source" => SOURCE, "party" => original_party, "az_native_win" => false}
      end
      attempt[ATTACHMENT] = true
      pbMessage(_INTL("Registro local confirmado. AZ está no pátio adiante."))
      true
    ensure
      @hall_register_active = false
    end
  end

  def self.recover
    local = flags
    return false unless local && az_open? && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Quer recuperar sua equipe para o duelo no pátio?")) &&
                        flags.equal?(local) && az_open?
    $player.heal_party
    pbMessage(_INTL("Sua equipe está recuperada."))
    true
  end

  def self.return_post
    return unless flags
    pbMessage(_INTL("O retorno ao Hall está ao sul. Voltar ou perder o duelo não apaga seu registro do Hall."))
  end

  def self.az
    return false if @az_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return az_blocked unless local && az_open?
    return false unless authored_contact?(AZ_EVENT, map, actor, player)
    source = proven_run(local)
    record = archive(local)
    return false unless source && record
    if record["az_native_win"] == true
      pbMessage(_INTL("AZ: Obrigado pela batalha. O memorial está aberto."))
      return false
    end
    @az_active = true
    begin
      return false unless pbConfirmMessage(_INTL("AZ: Aceita o meu desafio?")) && flags.equal?(local) &&
                          proven_run(local).equal?(source) && archive(local).equal?(record) && az_open? &&
                          record["az_native_win"] != true && authored_contact?(AZ_EVENT, map, actor, player)
      decision = BlueKalosLeagueEntry.native_result(:BLUE_KALOS_EPILOGUE_AZ, "AZ")
      return false unless flags.equal?(local) && proven_run(local).equal?(source) &&
                          archive(local).equal?(record) && az_open? &&
                          record["az_native_win"] != true && authored_contact?(AZ_EVENT, map, actor, player)
      if decision == 1
        record["az_native_win"] = true
        pbMessage(_INTL("AZ: Obrigado pelo duelo. Seu registro agora pode ser consultado no memorial adiante."))
        return true
      end
      if [2, 3, 5].include?(decision)
        pbMessage(_INTL("A saída fica ao sul. Seu registro continua guardado; você pode recuperar a equipe e tentar outra vez."))
      end
      false
    ensure
      @az_active = false
    end
  end

  def self.show_party
    return unless flags
    return memorial_blocked unless memorial_open?
    data = archive
    names = data["party"].map do |row|
      species = GameData::Species.try_get(row["species"])
      _INTL("{1} Nv. {2}", species.name, row["level"])
    end
    pbMessage(_INTL("Equipe do registro original de Kalos: {1}.", names.join(", ")))
  end
end
