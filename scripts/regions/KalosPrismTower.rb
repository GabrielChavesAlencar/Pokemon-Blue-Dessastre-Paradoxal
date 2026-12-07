# Gated native quiz/battles only, no city exits or shared switches.
module BlueKalosPrismTower
  READY_FILE = "Data/blue-kalos-prism-tower-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_PRISM_TOWER_V1_READY".freeze
  REGION = "KALOS".freeze
  BADGE = "VOLTAGE".freeze
  CLEMONT_EVENT = [5153, 2901, "KALOS_LEADER_CLEMONT", 10, 4].freeze
  CORRECT = [2, 0, 2, 1].freeze
  QUIZ_EVENTS = [
    [2901, "KALOS_PRISM_BONNIE_ONE", 7, 18].freeze,
    [2902, "KALOS_PRISM_BONNIE_TWO", 22, 15].freeze,
    [2903, "KALOS_PRISM_BONNIE_THREE", 8, 9].freeze,
    [2904, "KALOS_PRISM_BONNIE_FOUR", 22, 5].freeze
  ].freeze
  OPPONENTS = [
    [:BLUE_KALOS_PRISM_STUDENT, %w[Arno Sherlock Finnian]],
    [:BLUE_KALOS_PRISM_STAR, %w[Estel Nelly Helene]],
    [:BLUE_KALOS_PRISM_ACE, %w[Mathis Maxim Rico]],
    [:BLUE_KALOS_PRISM_FAN, %w[Abigail Lydie Tara]]
  ].freeze

  def self.flags
    return nil unless defined?(BlueKalosPowerGenerator)
    BlueKalosPowerGenerator.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.entry_open?
    !!(flags && ready? && BlueKalosPowerGenerator.power_online?)
  end

  def self.entry_blocked
    return unless flags
    pbMessage(_INTL("A Torre Prisma precisa de energia para abrir."))
  end

  def self.key(index)
    "prism_quiz_clear_#{index}"
  end

  def self.arena_open?
    local = flags
    !!(local && entry_open? && CORRECT.each_index.all? { |index| local[key(index)] == true })
  end

  def self.arena_blocked
    return unless flags
    return entry_blocked unless entry_open?
    pbMessage(_INTL("Resolva as quatro perguntas de Bonnie e vença os desafios corretos para subir."))
  end

  def self.guide
    return unless entry_open?
    pbMessage(_INTL("Resolva quatro perguntas na ordem. Cada escolha leva a uma batalha, mas só a resposta certa abre a próxima estação."))
  end

  def self.question(index)
    case index
    when 0
      [_INTL("Qual destes Pokémon tem cauda de raio e bochechas vermelhas?"), ["Emolga", "Dedenne", "Pikachu"]]
    when 1
      [_INTL("Qual destes Pokémon evolui para Fletchinder?"), ["Fletchling", "Pidgey", "Taillow"]]
    when 2
      [_INTL("Qual destes três Pokémon é do tipo Água?"), ["Pansage", "Pansear", "Panpour"]]
    when 3
      [_INTL("Qual destes Pokémon evolui de Spewpa?"), ["Butterfree", "Vivillon", "Mothim"]]
    end
  end

  def self.native_win?(kind, name)
    return false unless entry_open? && defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        BlueKalosOpening.has_partner? && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      TrainerBattle.start_core(kind, name, 0) == 1
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
  end

  def self.quiz_contact?(local, index, map, actor, player)
    return false unless local && flags.equal?(local) && entry_open? &&
                        index.is_a?(Integer) && index.between?(0, QUIZ_EVENTS.size - 1) &&
                        map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = QUIZ_EVENTS[index]
    event = events[id]
    !!(event && event.id == id && event.map_id == map.map_id && event.name == name &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.quiz_sequence?(local, index)
    (0...index).all? { |previous| local[key(previous)] == true }
  end

  def self.quiz(index)
    return false if @quiz_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return false unless quiz_contact?(local, index, map, actor, player)
    return false if local[key(index)] == true
    unless quiz_sequence?(local, index)
      pbMessage(_INTL("Bonnie: Comece pela estação anterior."))
      return false
    end
    @quiz_active = true
    begin
      text, options = question(index)
      answer = pbMessage(text, options + [_INTL("Cancelar")], -1)
      return false unless answer.is_a?(Integer) && answer.between?(0, options.size - 1)
      return false unless quiz_contact?(local, index, map, actor, player) &&
                          quiz_sequence?(local, index) && local[key(index)] != true
      kind, names = OPPONENTS[index]
      prior = "prism_wrong_win_#{index}_#{answer}"
      if answer != CORRECT[index] && local[prior] == true
        pbMessage(_INTL("Bonnie: Essa opção não abre a próxima estação. Tente outra."))
        return false
      end
      return false unless native_win?(kind, names[answer]) &&
                          quiz_contact?(local, index, map, actor, player) &&
                          quiz_sequence?(local, index) && local[key(index)] != true
      if answer == CORRECT[index]
        local[key(index)] = true
        pbMessage(_INTL("Bonnie: Você acertou e venceu! Pode prosseguir."))
        return true
      end
      local[prior] = true
      pbMessage(_INTL("Bonnie: Você venceu a batalha, mas essa não era a resposta. Tente de novo."))
      false
    ensure
      @quiz_active = false
    end
  end

  def self.clemont_contact?(local, state, map, actor, player, leader)
    return false unless local && flags.equal?(local) && BlueKalosOpening.regional_state.equal?(state) &&
                        arena_open? && map && $game_map.equal?(map) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player) && leader
    id, slot, name, x, y = CLEMONT_EVENT
    events = map.events if map.respond_to?(:events)
    !!(map.map_id == id && events.is_a?(Hash) && events[slot].equal?(leader) &&
       leader.id == slot && leader.map_id == id && leader.name == name &&
       [leader.x, leader.y] == [x, y] && actor.pbFacingEvent(true).equal?(leader))
  end

  def self.thunderbolt(local, bag, context)
    return false unless bag && $bag.equal?(bag) && clemont_contact?(*context) && voltage_open?
    return false if local["prism_tm24_received"] == true
    tm = GameData::Item.try_get(:TM24)
    return false unless tm && tm.respond_to?(:move) && tm.move == :THUNDERBOLT
    unless pbReceiveItem(:TM24)
      pbMessage(_INTL("Clemont: Volte quando houver espaço para esta MT."))
      return false
    end
    return false unless $bag.equal?(bag) && clemont_contact?(*context) && voltage_open?
    local["prism_tm24_received"] = true
    true
  end

  def self.voltage_open?
    local = flags
    state = BlueKalosOpening.regional_state
    !!(local && state && local["prism_clemont_won"] == true && defined?(BlueRegions) &&
      BlueRegions.known?(REGION) && BlueRegions.local_achievements(state, REGION).include?(BADGE))
  end

  def self.clemont
    return false if @clemont_active
    local, state = flags, BlueKalosOpening.regional_state
    map, actor, player, bag = $game_map, $game_player, $player, $bag
    events = map.events if map && map.respond_to?(:events)
    leader = events[CLEMONT_EVENT[1]] if events.is_a?(Hash)
    context = [local, state, map, actor, player, leader]
    return false unless clemont_contact?(*context) && defined?(BlueRegions) &&
                        state && BlueRegions.known?(REGION) && BlueRegions.unlocked(state).include?(REGION) &&
                        state["achievements"].is_a?(Hash) && BlueRegions.info(REGION)["milestones"].include?(BADGE)
    ledger = state["achievements"]
    badges = ledger[REGION]
    expected = BlueRegions.info(REGION)["milestones"]
    return false unless badges.nil? || (badges.is_a?(Array) && badges.uniq == badges &&
                                        badges.all? { |key| expected.include?(key) })
    original = badges&.dup
    @clemont_active = true
    begin
      if BlueRegions.local_achievements(state, REGION).include?(BADGE)
        return thunderbolt(local, bag, context) if voltage_open? && local["prism_tm24_received"] != true
        return false
      end
      # A missing badge must not regrant a contradictory old win.
      return false if local["prism_clemont_won"] == true
      pbMessage(_INTL("Clemont: Vamos colocar sua estratégia à prova!"))
      return false unless clemont_contact?(*context) && state["achievements"].equal?(ledger) &&
                          ledger[REGION].equal?(badges) && ledger[REGION] == original &&
                          local["prism_clemont_won"] != true
      return false unless native_win?(:BLUE_KALOS_PRISM_LEADER, "Clemont") && clemont_contact?(*context) &&
                          state["achievements"].equal?(ledger) && ledger[REGION].equal?(badges) &&
                          ledger[REGION] == original && local["prism_clemont_won"] != true
      return false unless BlueRegions.award(state, REGION, BADGE) == true
      local["prism_clemont_won"] = true
      pbMessage(_INTL("Clemont: Você conquistou a Insígnia Voltage!"))
      thunderbolt(local, bag, context)
      true
    ensure
      @clemont_active = false
    end
  end

  private_class_method :clemont_contact?, :thunderbolt
end
