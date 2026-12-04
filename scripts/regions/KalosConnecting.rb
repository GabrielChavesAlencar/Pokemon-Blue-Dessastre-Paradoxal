# Source-only optional Château and southern Connecting Cave episode.
# No global hooks, ranks, trainer shortcuts, or save migrations.
module BlueKalosConnecting
  READY_FILE = "Data/blue-kalos-connecting-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_CONNECTING_V1_READY".freeze
  TRAINERS = {
    Camille: :BLUE_KALOS_CHATEAU_WOMAN,
    Estelle: :BLUE_KALOS_CHATEAU_WOMAN,
    Evran: :BLUE_KALOS_CHATEAU_MAN
  }.freeze

  # Native scientist on the route between the west bank and upper Route 8.
  SCIENTIST_CONTACT = [5025, 601, "KALOS_CAVE_SCIENTIST", 14, 12].freeze

  def self.flags
    return nil unless defined?(BlueKalosRouteSeven) && BlueKalosRouteSeven.bridge_open?
    BlueKalosRouteSeven.flags
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.west_sign
    return unless flags
    pbMessage(_INTL("O Château fica ao norte da estrada. Depois dele, a passagem sul da caverna leva à Rota 8."))
    true
  end

  def self.viola_admission?(local)
    return false unless local && flags.equal?(local) && local["viola_defeated"] == true &&
                        defined?(BlueKalosOpening) && defined?(BlueRegions)
    state = BlueKalosOpening.regional_state
    !!(state && BlueRegions.known?("KALOS") &&
       BlueRegions.local_achievements(state, "KALOS").include?("BUG"))
  end

  def self.admitted?(local)
    !!(ready? && viola_admission?(local) && local["chateau_registered"] == true)
  end

  def self.base_title(player)
    return _INTL("Barão ou Baronesa") unless player && player.respond_to?(:female?)
    player.female? ? _INTL("Baronesa") : _INTL("Barão")
  end

  def self.reception
    local = flags
    return false unless local
    unless ready? && viola_admission?(local)
      pbMessage(_INTL("Hennessy: A admissão ao salão exige a vitória sobre Viola e a Insígnia Inseto."))
      return false
    end
    book = local["chateau_opening_wins"]
    return false unless book.nil? || book.is_a?(Hash)
    player = $player
    return false unless player
    unless local["chateau_registered"] == true
      return false if local.key?("chateau_registered") && local["chateau_registered"] != false
      return false unless pbConfirmMessage(_INTL("Hennessy: Quer se registrar para disputar os duelos do primeiro salão?"))
      return false unless $player.equal?(player) && ready? && viola_admission?(local) &&
                          local["chateau_opening_wins"].equal?(book)
      local["chateau_registered"] = true
    end
    victories = TRAINERS.keys.count { |name| book && book[name.to_s] == true }
    pbMessage(_INTL("Hennessy: Seu título inicial é {1}.", base_title(player)))
    pbMessage(_INTL("Vitórias registradas nesta primeira sala: {1} de {2}.", victories, TRAINERS.length))
    pbMessage(_INTL("Hennessy: Promoções e decretos ainda não estão disponíveis. Para voltar à Rota 7, use a porta ao sul."))
    true
  end

  def self.duel_context?(local, book, key, player, map, temp)
    !!(admitted?(local) && local["chateau_opening_wins"].equal?(book) &&
       (!book || book[key.to_s] != true) && player && $player.equal?(player) &&
       map && $game_map.equal?(map) && temp && $game_temp.equal?(temp) &&
       temp.respond_to?(:waiting_trainer) && !temp.waiting_trainer && temp.battle_rules.empty? &&
       BlueKalosOpening.has_partner? && !BattleCreationHelperMethods.skip_battle?)
  end

  def self.challenger(key)
    return false if @duel_active
    local = flags
    return false unless local && TRAINERS.key?(key)
    unless admitted?(local)
      pbMessage(_INTL("Antes de batalhar, apresente-se a Hennessy no salão."))
      return false
    end
    book = local["chateau_opening_wins"]
    return false unless book.nil? || book.is_a?(Hash)
    if book && book[key.to_s] == true
      pbMessage(_INTL("Nossa primeira disputa já está registrada."))
      return false
    end
    player, map, temp = $player, $game_map, $game_temp
    return false unless duel_context?(local, book, key, player, map, temp)
    @duel_active = true
    begin
      return false unless pbConfirmMessage(_INTL("Aceita o duelo com {1}?", key.to_s)) &&
                          duel_context?(local, book, key, player, map, temp)
      begin
        setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
        rules = temp.battle_rules.dup
        decision = TrainerBattle.start_core(TRAINERS.fetch(key), key.to_s, 0)
      rescue StandardError
        temp.clear_battle_rules if rules && temp.battle_rules == rules
        raise
      end
      return false unless decision == 1 && admitted?(local) &&
                          local["chateau_opening_wins"].equal?(book)
      local["chateau_opening_wins"] ||= {}
      local["chateau_opening_wins"][key.to_s] = true
      true
    ensure
      @duel_active = false
    end
  end

  def self.scientist_contact
    local, map, actor, player = flags, $game_map, $game_player, $player
    return nil unless local && map && map.respond_to?(:map_id) && map.respond_to?(:events) &&
                      actor && actor.respond_to?(:pbFacingEvent) &&
                      actor.respond_to?(:x) && actor.respond_to?(:y) &&
                      player && player.respond_to?(:party) && player.respond_to?(:heal_party)
    owner, id, name, x, y = SCIENTIST_CONTACT
    mid = map.map_id
    return nil unless mid.is_a?(Integer) && (mid == owner || mid.between?(1, 999))
    events = map.events
    return nil unless events.is_a?(Hash)
    event, party = events[id], player.party
    return nil unless event && event.id == id && event.map_id == mid && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list) && event.list.is_a?(Array) &&
                      party.is_a?(Array) && !party.empty?
    ops = event.list.map { |command| [command.code, command.parameters] }
    return nil unless ops == [[355, ["BlueKalosConnecting.scientist"]], [0, []]]
    [local, map, actor, player, event, BlueKalosOpening.regional_state, party, [actor.x, actor.y]]
  end

  def self.scientist
    return false if @scientist_busy
    contact = scientist_contact
    return false unless contact
    player, party = contact.values_at(3, 6)
    members = party.dup
    @scientist_busy = true
    begin
      return false unless pbConfirmMessage(_INTL("Cientista: Quer descansar seus Pokémon antes de continuar?"))
      now = scientist_contact
      return false unless now && now.last == contact.last &&
                          now[0...-1].zip(contact[0...-1]).all? { |a, b| a.equal?(b) } &&
                          party.size == members.size &&
                          party.zip(members).all? { |a, b| a.equal?(b) }
      player.heal_party
      # This is not a Pokémon Center; do not change any respawn checkpoint.
      pbMessage(_INTL("Cientista: Pronto! O túnel sul leva à parte alta da Rota 8."))
      true
    ensure
      @scientist_busy = false
    end
  end

  def self.cliff_sign
    return unless flags
    pbMessage(_INTL("A saída da caverna leva de volta à Rota 7. A trilha costeira adiante ainda está fechada."))
    true
  end
end
