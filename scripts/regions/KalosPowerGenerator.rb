# Local grid only. No shared switch, access override, taxi or Lumiose transfer.
module BlueKalosPowerGenerator
  READY_FILE = "Data/blue-kalos-power-generator-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_POWER_GENERATOR_V1_READY".freeze
  GRID = "kalos_power_grid".freeze
  MASKED_VISIT = "kalos_power_masked_visit".freeze
  MASKED_REWARD = "kalos_power_masked_full_restore_pair".freeze
  TRANSMITTING = "USINA_KALOS_RESTORED_V1".freeze
  WING = [:one, :two, :three, :four, :five, :six].freeze
  TRAINERS = {
    one: [:BLUE_KALOS_POWER_GEN_M, "Recruta", 1, "power_gen_flare_1"],
    two: [:BLUE_KALOS_POWER_GEN_M, "Recruta", 2, "power_gen_flare_2"],
    three: [:BLUE_KALOS_POWER_GEN_M, "Recruta", 3, "power_gen_flare_3"],
    four: [:BLUE_KALOS_POWER_GEN_F, "Recruta", 4, "power_gen_flare_4"],
    five: [:BLUE_KALOS_POWER_GEN_F, "Recruta", 5, "power_gen_flare_5"],
    six: [:BLUE_KALOS_POWER_GEN_F, "Recruta", 6, "power_gen_flare_6"],
    admin: [:BLUE_KALOS_POWER_ADMIN, "Administrador", 0, "power_gen_admin_won"],
    aliana: [:BLUE_KALOS_POWER_ALIANA, "Aliana", 0, "power_gen_aliana_won"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosPowerPlant)
    BlueKalosPowerPlant.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.won?(local, stage)
    local && TRAINERS.key?(stage) && local[TRAINERS[stage][3]] == true
  end

  def self.generator_open?
    local = flags
    !!(local && ready? && BlueKalosPowerPlant.hall_open? && local["power_plant_corridor_won"] == true)
  end

  def self.command_open?
    local = flags
    !!(local && generator_open? && WING.all? { |key| won?(local, key) })
  end

  def self.combat_complete?
    local = flags
    !!(local && command_open? && won?(local, :admin) && won?(local, :aliana))
  end

  # Town/transport code must independently authorize its own portals.
  def self.power_online?
    local = flags
    !!(local && combat_complete? && local[GRID] == TRANSMITTING)
  end

  def self.generator_blocked
    return unless flags
    pbMessage(_INTL("O recruta da ala de acesso ainda está protegendo o gerador."))
  end

  def self.command_blocked
    local = flags
    return unless local
    defeated = WING.count { |key| won?(local, key) }
    pbMessage(_INTL("A sala de comando está fechada. Recrutas do gerador vencidos: {1}/{2}.", defeated, WING.size))
  end

  def self.wing_status
    return unless flags
    if power_online?
      pbMessage(_INTL("Rede restabelecida. O gerador voltou a transmitir energia."))
    elsif generator_open?
      pbMessage(_INTL("Ala de acesso livre. A Equipe Flare ainda controla os geradores."))
    else
      BlueKalosPowerPlant.crisis_panel
    end
  end

  def self.road_status
    return unless flags
    if power_online?
      pbMessage(_INTL("A energia foi restabelecida, mas a passagem para Lumiose continua interditada."))
    else
      BlueKalosPowerPlant.lumiose_sign
    end
  end

  def self.battle_gate?(local, key)
    return false unless local && flags.equal?(local) && generator_open? && !won?(local, key)
    return true unless [:admin, :aliana].include?(key)
    command_open? && (key == :admin || won?(local, :admin))
  end

  # The command room reuses these numbers from the generator gallery.
  # Distinguish the owner, original battle page and the player-facing object.
  COMMAND_MAP_ID = 5156
  COMMAND_CONTACTS = {
    admin: [2701, "KALOS_POWER_ADMIN", 9, 13].freeze,
    aliana: [2702, "KALOS_POWER_ALIANA", 15, 10].freeze
  }.freeze

  def self.command_battle_contact(key, map, actor)
    return nil unless COMMAND_CONTACTS.key?(key) && map && $game_map.equal?(map) &&
                      map.respond_to?(:map_id) && map.respond_to?(:events) &&
                      actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    mid = map.map_id
    return nil unless mid.is_a?(Integer) && (mid == COMMAND_MAP_ID || mid.between?(1, 999))
    id, name, x, y = COMMAND_CONTACTS.fetch(key)
    event = map.events[id] if map.events.is_a?(Hash)
    return nil unless event && event.id == id && event.map_id == mid && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list)
    page = event.list
    return nil unless page.is_a?(Array) &&
                      page.map { |c| [c.code, c.parameters] } ==
                        [[355, ["BlueKalosPowerGenerator.battle(:#{key})"]], [0, []]]
    [event, page]
  end

  def self.battle(key)
    return false if @battle_active
    local = flags
    info = TRAINERS[key]
    return false unless local && info && generator_open?
    map, actor, player, temp = $game_map, $game_player, $player, $game_temp
    is_command = COMMAND_CONTACTS.key?(key)
    contact = command_battle_contact(key, map, actor) if is_command
    return false if is_command && !contact
    if key == :aliana && command_open? && !won?(local, :admin)
      pbMessage(_INTL("Aliana: O administrador ainda não terminou com você."))
      return false
    end
    return false unless battle_gate?(local, key)
    return false unless defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        BlueKalosOpening.has_partner? && map && actor && temp &&
                        temp.battle_rules.is_a?(Hash) && temp.battle_rules.empty? &&
                        !BattleCreationHelperMethods.skip_battle?
    kind, name, version, result_key = info
    @battle_active = true
    begin
      setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
      rules = temp.battle_rules
      owned_rules = rules.dup
      begin
        result = TrainerBattle.start_core(kind, name, version)
      rescue StandardError
        if $game_temp.equal?(temp) && temp.battle_rules.equal?(rules) && rules == owned_rules
          temp.clear_battle_rules
        end
        raise
      end
      return false unless result == 1 && $game_temp.equal?(temp) && $game_map.equal?(map) &&
                          $game_player.equal?(actor) && $player.equal?(player) && battle_gate?(local, key)
      if is_command
        current = command_battle_contact(key, map, actor)
        return false unless current && current[0].equal?(contact[0]) && current[1].equal?(contact[1])
      end
      local[result_key] = true
      if key == :aliana
        pbMessage(_INTL("A Equipe Flare recuou. Agora o console pode restabelecer a transmissão."))
      end
      true
    ensure
      @battle_active = false
    end
  end

  # 5156 is the existing MapID reservation. Detached legacy Kalos proofs use
  # small IDs but must still run the original console page, never another block.
  GRID_CONTACT = [COMMAND_MAP_ID, 2703, "KALOS_POWER_GRID_CONTROL", 13, 6].freeze

  def self.grid_contact
    local, map, actor, player, bag = flags, $game_map, $game_player, $player, $bag
    return nil unless local && ready? && map && player &&
                      map.respond_to?(:map_id) && map.respond_to?(:events) &&
                      actor && actor.respond_to?(:pbFacingEvent) &&
                      actor.respond_to?(:x) && actor.respond_to?(:y)
    owner, id, name, x, y = GRID_CONTACT
    mid = map.map_id
    return nil unless mid.is_a?(Integer) && (mid == owner || mid.between?(1, 999))
    events = map.events
    event = events[id] if events.is_a?(Hash)
    return nil unless event && event.id == id && event.name == name && event.map_id == mid &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list)
    page = event.list
    return nil unless page.is_a?(Array) &&
                      page.map { |c| [c.code, c.parameters] } ==
                        [[355, ["BlueKalosPowerGenerator.restore_grid"]], [0, []]]
    [local, map, actor, player, bag, event, page, [actor.x, actor.y]]
  end

  def self.same_grid_contact?(original)
    now = grid_contact
    !!(now && (0..6).all? { |i| now[i].equal?(original[i]) } && now[7] == original[7])
  end

  def self.masked_visit(contact)
    local, _, _, _, bag = contact
    return false unless same_grid_contact?(contact) && power_online?
    unless local.key?(MASKED_VISIT)
      pbMessage(_INTL("Mascarado: Viemos investigar a queda de energia, mas você chegou antes de nós."))
      return false unless same_grid_contact?(contact) && power_online? && !local.key?(MASKED_VISIT)
      pbMessage(_INTL("Mascarada: A Usina está segura de novo. Temos algo que pode ajudar na sua viagem."))
      return false unless same_grid_contact?(contact) && power_online? && !local.key?(MASKED_VISIT)
      local[MASKED_VISIT] = true
    end
    return false unless local[MASKED_VISIT] == true && !local.key?(MASKED_REWARD)
    return false unless bag && bag.respond_to?(:add_all) && bag.respond_to?(:quantity) &&
                        defined?(GameData::Item)
    item = GameData::Item.try_get(:FULLRESTORE)
    return false unless item && item.id == :FULLRESTORE
    before = bag.quantity(item.id)
    return false unless before.is_a?(Integer) && before >= 0 && same_grid_contact?(contact) &&
                        power_online? && local[MASKED_VISIT] == true && !local.key?(MASKED_REWARD)
    added = bag.add_all(item.id, 2)
    unless added && bag.quantity(item.id) == before + 2
      pbMessage(_INTL("Mascarada: Abra espaço para os dois itens e volte ao console.")) if
        same_grid_contact?(contact) && power_online?
      return false
    end
    # Commit immediately to the same record whose bag was just changed. Do
    # not let a context change during a bag hook clear a real delivery and
    # create a duplicate next time. No output is shown to a different context.
    local[MASKED_REWARD] = true
    if same_grid_contact?(contact) && power_online?
      pbMessage(_INTL("Os dois mascarados entregaram 2 {1}.", item.portion_name_plural))
    end
    true
  end

  def self.restore_grid
    return false if @console_active
    contact = grid_contact
    return false unless contact
    local = contact[0]
    @console_active = true
    begin
      if power_online?
        pbMessage(_INTL("A rede de energia de Kalos já está em funcionamento."))
        return masked_visit(contact)
      end
      unless combat_complete?
        pbMessage(_INTL("O comando ainda está bloqueado pela Equipe Flare."))
        return false
      end
      return false unless local[GRID].nil? && pbConfirmMessage(_INTL("Restabelecer a transmissão de energia?"))
      return false unless same_grid_contact?(contact) && combat_complete? && local[GRID].nil?
      local[GRID] = TRANSMITTING
      pbMessage(_INTL("A Usina retomou a transmissão de energia em Kalos."))
      masked_visit(contact)
      true
    ensure
      @console_active = false
    end
  end
end
