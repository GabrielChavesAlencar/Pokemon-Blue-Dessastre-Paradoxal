# An isolated attempt owns its receipts; nothing here writes champion state.
module BlueKalosLeagueEntry
  READY_FILE = "Data/blue-kalos-league-entry-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LEAGUE_ENTRY_V1_READY".freeze
  ATTEMPT = "kalos_league_attempt_v1".freeze
  DESK = [5086, 5101, "LEAGUE_ATTEMPT_DESK", 13, 12].freeze
  CHAMBERS = {malva: [:BLUE_KALOS_E4_MALVA, "Malva"], siebold: [:BLUE_KALOS_E4_SIEBOLD, "Siebold"]}.freeze
  INITIAL_CHAMBERS = %w[malva siebold].freeze
  EXTRA_CHAMBERS = %w[wikstrom drasna].freeze
  CHAMBER_KEYS = (INITIAL_CHAMBERS + EXTRA_CHAMBERS).freeze
  CHAMBER_EVENTS = {
    malva: [5101, "LEAGUE_MALVA", 10, 5].freeze,
    siebold: [5101, "LEAGUE_SIEBOLD", 10, 5].freeze,
    wikstrom: [5201, "LEAGUE_WIKSTROM", 10, 5].freeze,
    drasna: [5201, "LEAGUE_DRASNA", 10, 5].freeze
  }.freeze

  def self.flags
    BlueKalosVictoryRoad.flags if defined?(BlueKalosVictoryRoad)
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.lobby_open?
    !!(flags && ready? && BlueKalosVictoryRoad.badges_ready? && BlueKalosVictoryRoad.upper_open?)
  end

  def self.attempt(local = flags)
    return nil unless local
    record = local[ATTEMPT]
    return nil unless record.is_a?(Hash) && record["schema"] == 1 &&
                      %w[active failed abandoned].include?(record["status"]) && record["wins"].is_a?(Hash)
    return nil unless record["wins"].all? { |key, result| CHAMBER_KEYS.include?(key) && result == true }
    return nil if record["status"] != "active" && !record["wins"].empty?
    record
  end

  def self.room_open?
    record = attempt
    !!(lobby_open? && record && record["status"] == "active")
  end

  def self.initial_rooms_clear?
    record = attempt
    !!(room_open? && record && INITIAL_CHAMBERS.all? { |key| record["wins"][key] == true })
  end

  def self.lobby_blocked
    return unless flags
    pbMessage(_INTL("A recepção só admite quem tem oito insígnias de Kalos e venceu o rival na Estrada da Vitória."))
  end

  def self.room_blocked
    return lobby_blocked unless lobby_open?
    pbMessage(_INTL("Registre uma tentativa no balcão antes de entrar em qualquer câmara."))
  end

  def self.summit_post
    return unless flags
    return lobby_blocked unless lobby_open?
    pbMessage(_INTL("A recepção fica ao norte. É possível voltar ao mirante pela mesma porta."))
  end

  def self.notice
    return unless flags
    if initial_rooms_clear?
      pbMessage(_INTL("Malva e Siebold foram vencidos nesta tentativa. As outras alas ainda estão fechadas."))
    else
      pbMessage(_INTL("Brasas a oeste, Marés a leste. A saída para o mirante permanece livre ao sul."))
    end
  end

  def self.replace_attempt(local, status)
    local[ATTEMPT] = {"schema" => 1, "status" => status, "wins" => {}}
  end

  def self.registrar_contact?(local, map, actor, player, desk)
    return false unless local && flags.equal?(local) && lobby_open? &&
                        map && $game_map.equal?(map) && map.map_id == DESK[0] &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player) && desk
    events = map.events if map.respond_to?(:events)
    id, slot, name, x, y = DESK
    !!(events.is_a?(Hash) && events[slot].equal?(desk) && desk.id == slot &&
       desk.name == name && desk.map_id == id && [desk.x, desk.y] == [x, y] &&
       actor.pbFacingEvent(true).equal?(desk))
  end

  def self.same_attempt?(local, record, snapshot)
    if record
      attempt(local).equal?(record) && Marshal.dump(record) == snapshot
    else
      !local.key?(ATTEMPT)
    end
  rescue TypeError
    false
  end

  def self.registrar
    return false if @registrar_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return lobby_blocked unless local && lobby_open?
    events = map.events if map && map.respond_to?(:events)
    desk = events[DESK[1]] if events.is_a?(Hash)
    contact = [local, map, actor, player, desk]
    return false unless registrar_contact?(*contact)
    previous = attempt(local)
    if local.key?(ATTEMPT) && !previous
      pbMessage(_INTL("O registro da tentativa precisa ser conferido. Não alterei suas vitórias."))
      return false
    end
    snapshot = Marshal.dump(previous) if previous
    @registrar_active = true
    begin
      if previous && previous["status"] == "active"
        choices = [_INTL("Continuar"), _INTL("Reiniciar"), _INTL("Encerrar"), _INTL("Voltar")]
        option = pbMessage(_INTL("Há uma tentativa em andamento. Sair para o mirante não apaga suas vitórias."), choices, -1)
        return false unless [1, 2].include?(option) && registrar_contact?(*contact) &&
                            same_attempt?(local, previous, snapshot)
        prompt = option == 1 ? _INTL("Reiniciar e apagar as vitórias desta tentativa?") :
                               _INTL("Encerrar e apagar as vitórias desta tentativa?")
        return false unless pbConfirmMessage(prompt) && registrar_contact?(*contact) &&
                            same_attempt?(local, previous, snapshot)
        if option == 2
          replace_attempt(local, "abandoned")
          return true
        end
        return false unless BlueKalosOpening.has_partner?
        replace_attempt(local, "active")
        pbMessage(_INTL("A nova tentativa começou sem vitórias registradas."))
        return true
      end
      unless BlueKalosOpening.has_partner?
        pbMessage(_INTL("Cuide da sua equipe no vestíbulo antes de registrar uma nova tentativa."))
        return false
      end
      return false unless pbConfirmMessage(_INTL("Registrar uma nova tentativa?")) &&
                          registrar_contact?(*contact) && same_attempt?(local, previous, snapshot) &&
                          BlueKalosOpening.has_partner?
      replace_attempt(local, "active")
      pbMessage(_INTL("Tentativa registrada. Você pode desafiar as câmaras abertas em qualquer ordem."))
      true
    ensure
      @registrar_active = false
    end
  rescue TypeError
    false
  end

  private_class_method :registrar_contact?, :same_attempt?

  def self.nurse
    local = flags
    return false unless local && lobby_open? && $player && !$player.party.empty?
    if room_open?
      pbMessage(_INTL("A enfermaria daqui só atende fora de uma tentativa. Você pode encerrá-la no balcão ou sair livremente."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Quer recuperar os Pokémon da sua equipe?")) &&
                        flags.equal?(local) && lobby_open? && !room_open?
    $player.heal_party
    pbMessage(_INTL("Sua equipe está recuperada."))
    true
  end

  def self.native_result(kind, name)
    return nil if @native_duel_active
    local, player, map, global, temp = flags, $player, $game_map, $PokemonGlobal, $game_temp
    record = attempt(local)
    return nil unless local && record && player && map && room_open? && BlueKalosOpening.has_partner? &&
                      global && global.respond_to?(:partner) && temp && temp.battle_rules.empty? &&
                      (!temp.respond_to?(:waiting_trainer) || !temp.waiting_trainer) &&
                      defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                      GameData::Trainer.exists?(kind, name, 0) && defined?(TrainerBattle) &&
                      TrainerBattle.respond_to?(:start_core) && defined?(BattleCreationHelperMethods) &&
                      BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                      !BattleCreationHelperMethods.skip_battle?
    # Stock after_battle heals for ANY registered ally, even with nopartner.
    # Never consume a companion from another campaign or heal within a streak.
    unless global.partner.nil?
      pbMessage(_INTL("Encerre o acompanhamento atual antes de disputar uma batalha da Liga."))
      return nil
    end
    @native_duel_active = true
    begin
      # A native loss/draw deliberately stays local, since this League is
      # isolated. The caller must consume the actual outcome, not infer a win.
      setBattleRule("single", "nopartner", "canlose", "cannotrun", "outcome", -1)
      decision = TrainerBattle.start_core(kind, name, 0)
      return nil unless flags.equal?(local) && attempt(local).equal?(record) && room_open? &&
                        $player.equal?(player) && $game_map.equal?(map) && $PokemonGlobal.equal?(global) &&
                        global.partner.nil? && $game_temp.equal?(temp)
      decision
    rescue StandardError
      temp.clear_battle_rules if $game_temp.equal?(temp)
      raise
    ensure
      @native_duel_active = false
    end
  end

  def self.roster_for(key)
    native = CHAMBERS[key]
    return native if native
    return nil unless EXTRA_CHAMBERS.include?(key.to_s) && defined?(BlueKalosLeagueWings)
    BlueKalosLeagueWings.roster_for(key)
  end

  def self.chamber_contact?(local, record, key, map, actor, player)
    spec = CHAMBER_EVENTS[key]
    return false unless spec && flags.equal?(local) && attempt(local).equal?(record) && room_open? &&
                        map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = spec
    event = events[id]
    !!(event && event.id == id && event.name == name && event.map_id == map.map_id &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.battle(key)
    return false if @chamber_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    roster = roster_for(key)
    record = attempt(local)
    return room_blocked unless local && roster && record && room_open?
    return false unless chamber_contact?(local, record, key, map, actor, player)
    receipt = key.to_s
    if record["wins"][receipt] == true
      pbMessage(_INTL("Esta câmara já foi vencida nesta tentativa. A saída está livre."))
      return false
    end
    @chamber_active = true
    begin
      return false unless pbConfirmMessage(_INTL("Começar a batalha contra {1}?", roster[1])) &&
                          chamber_contact?(local, record, key, map, actor, player) &&
                          roster_for(key) == roster && record["wins"][receipt] != true
      decision = native_result(*roster)
      return false unless chamber_contact?(local, record, key, map, actor, player) &&
                          roster_for(key) == roster && record["wins"][receipt] != true
      if decision == 1
        record["wins"][receipt] = true
        pbMessage(_INTL("Vitória registrada para esta tentativa. Volte pela porta sul."))
        return true
      end
      if [2, 3, 5].include?(decision)
        replace_attempt(local, "failed")
        pbMessage(_INTL("A tentativa acabou sem vitória. Volte pela saída, cuide da equipe e registre uma nova no balcão."))
      end
      false
    ensure
      @chamber_active = false
    end
  end
end
