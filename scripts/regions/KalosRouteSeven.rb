# Route 7 episode, loaded only by a future shared install.
# Essentials 21.1 WildBattle.start_core returns the actual outcome; its
# boolean wrapper would treat a successful escape as a win for this gate.
module BlueKalosRouteSeven
  READY_FILE = "Data/blue-kalos-route-seven-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_ROUTE_SEVEN_V1_READY".freeze
  RESULTS = {1 => "defeated", 4 => "caught"}.freeze
  MOVES = [:TACKLE, :DEFENSECURL, :AMNESIA, :LICK].freeze

  # Authored R07 east contact. Legacy snapshots can use an allocated
  # lower MapID, but still need the exact map event and its active page.
  KEEPER_CONTACT = [5112, 501, "KALOS_R07_FLUTE_KEEPER", 6, 9].freeze

  def self.keeper_contact
    local, map, actor, player = flags, $game_map, $game_player, $player
    return nil unless local && map && map.respond_to?(:map_id) && map.respond_to?(:events) &&
                      actor && actor.respond_to?(:pbFacingEvent) &&
                      actor.respond_to?(:x) && actor.respond_to?(:y) && player
    owner, id, name, x, y = KEEPER_CONTACT
    mid = map.map_id
    return nil unless mid.is_a?(Integer) && (mid == owner || mid.between?(1, 999))
    events = map.events
    return nil unless events.is_a?(Hash)
    event = events[id]
    return nil unless event && event.id == id && event.map_id == mid && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list) && event.list.is_a?(Array)
    ops = event.list.map { |command| [command.code, command.parameters] }
    return nil unless ops == [[355, ["BlueKalosRouteSeven.play_flute"]], [0, []]]
    [local, map, actor, player, event, BlueKalosOpening.regional_state, [actor.x, actor.y]]
  end

  def self.same_keeper_contact?(before)
    now = keeper_contact
    now && now.last == before.last && now[0...-1].zip(before[0...-1]).all? { |a, b| a.equal?(b) }
  end

  def self.flags
    return nil unless defined?(BlueKalosCamphrier) && BlueKalosCamphrier.r05_open?
    BlueKalosCamphrier.flags
  end

  def self.bridge_open?
    local = flags
    !!(local && RESULTS.value?(local["r07_snorlax_result"]))
  end

  def self.bridge_blocked
    return unless flags
    if flags["palace_flute_loan"] == true
      pbMessage(_INTL("A Flauta Poké já está disponível. Fale com o guardião da ponte para acordar Snorlax."))
    else
      pbMessage(_INTL("Snorlax bloqueia a ponte. Vá ao Palácio Parfum buscar a Flauta Poké e volte para falar com o guardião."))
    end
  end

  def self.bridge_sign
    return unless flags
    if bridge_open?
      pbMessage(_INTL("A ponte está livre. Siga para a parte oeste da Rota 7."))
    else
      bridge_blocked
    end
  end

  def self.ready?
    defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.foe
    return unless GameData::Species.try_get(:SNORLAX) &&
                  GameData::Item.try_get(:SITRUSBERRY) &&
                  MOVES.all? { |move| GameData::Move.try_get(move) }
    mon = Pokemon.new(:SNORLAX, 15)
    mon.shiny = false
    mon.super_shiny = false
    mon.ability_index = rand(2)
    mon.item = :SITRUSBERRY
    mon.forget_all_moves
    MOVES.each { |move| mon.learn_move(move) }
    mon
  end

  def self.encounter_context?(local, player, map, temp)
    !!(local && flags.equal?(local) && local["palace_flute_loan"] == true &&
       !local.key?("r07_snorlax_result") && player && $player.equal?(player) &&
       map && $game_map.equal?(map) && BlueKalosOpening.has_partner? && ready? &&
       temp && $game_temp.equal?(temp) && temp.battle_rules.empty? &&
       !BattleCreationHelperMethods.skip_battle?)
  end

  def self.play_flute
    return false if @engaged
    contact = keeper_contact
    return false unless contact
    local = contact.first
    return false if bridge_open?
    if local.key?("r07_snorlax_result")
      pbMessage(_INTL("O registro do Snorlax não pôde ser lido. O guardião não vai repetir um encontro já registrado."))
      return false
    end
    unless local["palace_flute_loan"] == true
      bridge_blocked
      return false
    end
    unless BlueKalosOpening.has_partner?
      pbMessage(_INTL("O guardião pede que você volte com um Pokémon capaz de batalhar."))
      return false
    end
    player, map, temp = $player, $game_map, $game_temp
    return false unless encounter_context?(local, player, map, temp)
    # Keep the guard throughout both dialogs and the native encounter.
    @engaged = true
    begin
      prompt = _INTL("Guardião: Posso tocar a flauta? A ponte só fica livre se você derrotar ou capturar Snorlax.")
      return false unless pbConfirmMessage(prompt) && same_keeper_contact?(contact) &&
                          encounter_context?(local, player, map, temp)
      snorlax = foe
      return false unless snorlax
      pbMessage(_INTL("O guardião tocou a Flauta Poké. Snorlax despertou!"))
      # A map/party change or foreign rule during either dialog must not give
      # this script ownership of the next battle or grant it a skipped win.
      return false unless same_keeper_contact?(contact) && encounter_context?(local, player, map, temp)
      begin
        setBattleRule("single", "canRun", "cannotLose", "outcome", -1)
        encounter_rules = temp.battle_rules.dup
        outcome = WildBattle.start_core(snorlax)
      rescue StandardError
        temp.clear_battle_rules if encounter_rules && temp.battle_rules == encounter_rules
        raise
      end
      result = RESULTS[outcome]
      unless result
        if outcome == 3
          pbMessage(_INTL("Snorlax voltou a dormir. O guardião pode tentar outra vez quando você estiver pronto."))
        end
        return false
      end
      return false unless same_keeper_contact?(contact) && $game_temp.equal?(temp) &&
                          local["palace_flute_loan"] == true && !local.key?("r07_snorlax_result")
      local["r07_snorlax_result"] = result
      pbMessage(_INTL("Guardião: A ponte está livre. Você já pode seguir para oeste."))
      true
    ensure
      @engaged = false
    end
  end

  def self.west_sign
    return unless bridge_open?
    pbMessage(_INTL("O caminho margeia o rio. A entrada da caverna adiante ainda está fechada."))
  end
end
