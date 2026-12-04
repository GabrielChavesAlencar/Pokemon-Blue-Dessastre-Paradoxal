# Native regional Fairy milestone. No factory or city-exit change.
module BlueKalosLaverreGym
  REGION = "KALOS".freeze
  BADGE = "FAIRY".freeze
  READY_FILE = "Data/blue-kalos-laverre-gym-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LAVERRE_GYM_V1_READY".freeze
  TRAINERS = {
    blossom: ["Blossom", "laverre_blossom_won"], kali: ["Kali", "laverre_kali_won"],
    linnea: ["Linnea", "laverre_linnea_won"], katherine: ["Katherine", "laverre_katherine_won"]
  }.freeze
  SEALS = {west: ["laverre_west_seal", [:blossom, :kali]],
           east: ["laverre_east_seal", [:linnea, :katherine]]}.freeze
  SEAL_EVENTS = {
    west: [3303, "KALOS_FAIRY_WEST_SEAL", 5, 5].freeze,
    east: [3303, "KALOS_FAIRY_EAST_SEAL", 16, 5].freeze
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosLaverreServices)
    BlueKalosLaverreServices.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.gym_open?
    !!(flags && ready? && defined?(BlueKalosLaverreTrail) && BlueKalosLaverreTrail.route_open?)
  end

  def self.gym_blocked
    return unless flags
    pbMessage(_INTL("O ginásio só abre após o retorno da energia e a vitória sobre Clemont."))
  end

  def self.arena_open?
    local = flags
    !!(local && gym_open? && SEALS.values.all? { |key, _| local[key] == true } &&
      TRAINERS.values.all? { |_, win| local[win] == true })
  end

  def self.arena_blocked
    return unless flags
    return gym_blocked unless gym_open?
    pbMessage(_INTL("A porta de Valerie precisa dos dois selos. Vença as treinadoras de cada ala e toque nos painéis."))
  end

  def self.guide
    return unless gym_open?
    pbMessage(_INTL("As portas ligam as duas alas ao vestíbulo e uma à outra. Cada ala tem um selo. A porta da líder está na ala leste."))
  end

  def self.seal_contact?(side, map, actor)
    spec = SEAL_EVENTS[side]
    return false unless spec && map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = spec
    event = events[id]
    !!(event && event.id == id && event.map_id == map.map_id && event.name == name &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.seal(side)
    local = flags
    info = SEALS[side]
    return false unless local && info && gym_open? && seal_contact?(side, $game_map, $game_player)
    receipt, challengers = info
    return false if local[receipt] == true
    unless challengers.all? { |challenger| local[TRAINERS.fetch(challenger)[1]] == true }
      pbMessage(_INTL("O selo não reage. Ainda há treinadoras desta ala para vencer."))
      return false
    end
    local[receipt] = true
    pbMessage(_INTL("Você ativou o selo desta ala."))
    true
  end

  def self.native_win?(kind, name)
    return false unless gym_open? && defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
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

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info
    name, win = info
    return false if local[win] == true
    return false unless native_win?(:BLUE_KALOS_LAVERRE_FURISODE, name) && flags.equal?(local) && gym_open?
    local[win] = true
    true
  end

  def self.fairy_open?
    local = flags
    state = BlueKalosOpening.regional_state
    !!(local && state && local["laverre_valerie_won"] == true && defined?(BlueRegions) &&
      BlueRegions.known?(REGION) && BlueRegions.local_achievements(state, REGION).include?(BADGE))
  end

  def self.dazzling_gleam(local)
    return false if local["laverre_tm99_received"] == true
    item = GameData::Item.try_get(:TM99)
    return false unless item && item.respond_to?(:move) && item.move == :DAZZLINGGLEAM
    unless pbReceiveItem(:TM99)
      pbMessage(_INTL("Valerie: Volte quando houver espaço para a MT."))
      return false
    end
    local["laverre_tm99_received"] = true
    true
  end

  def self.valerie
    local = flags
    return false unless local && arena_open? && defined?(BlueRegions)
    state = BlueKalosOpening.regional_state
    return false unless state && BlueRegions.known?(REGION) && BlueRegions.unlocked(state).include?(REGION) &&
                        state["achievements"].is_a?(Hash) && BlueRegions.info(REGION)["milestones"].include?(BADGE)
    old = state["achievements"][REGION]
    return false unless old.nil? || old.is_a?(Array)
    if BlueRegions.local_achievements(state, REGION).include?(BADGE)
      return dazzling_gleam(local) if fairy_open? && local["laverre_tm99_received"] != true
      return false
    end
    pbMessage(_INTL("Valerie: Os selos reconheceram você. Agora vamos batalhar."))
    return false unless native_win?(:BLUE_KALOS_VALERIE_LEADER, "Valerie") &&
                        flags.equal?(local) && BlueKalosOpening.regional_state.equal?(state) && arena_open?
    return false unless BlueRegions.award(state, REGION, BADGE) == true
    local["laverre_valerie_won"] = true
    pbMessage(_INTL("Valerie: Você conquistou a Insígnia Fada!"))
    dazzling_gleam(local)
    true
  end
end
