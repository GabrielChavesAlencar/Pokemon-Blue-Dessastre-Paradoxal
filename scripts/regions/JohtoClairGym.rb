# J16.4: Clair is a battle, not the awarding of Rising. Local proofs only.
module BlueJohtoClairGym
  KEY = "blackthorn_gym_authored_v1".freeze
  PREFIX = "JH_J16_BLACKTHORN_GYM_".freeze
  TRAINER = :BLUE_JOHTO_CLAIR_AUTHORED
  DEFAULT = [1, 0].freeze
  TARGET = [0, 1].freeze
  LEVERS = [[8, 14].freeze, [8, 8].freeze].freeze
  LANES = [[[4, 12].freeze, [12, 12].freeze].freeze,
           [[4, 6].freeze, [12, 6].freeze].freeze].freeze
  CLAIR_AT = [10, 2].freeze
  FIELDS = ["entered", "positions", "bridges", "clair_won"].freeze

  def self.register(city, door, destination, levers, bridges, clair)
    return false unless defined?(BlueJohtoBlackthornApproach) && BlueJohtoBlackthornApproach.city_map?(city) &&
                        defined?(BlueJohtoBlackthorn)
    return false unless door.is_a?(Array) && door.size == 2 && door[0].is_a?(Integer) && door[0].positive? &&
                        BlueJohtoBlackthornApproach.point?(door[1])
    return false unless destination.is_a?(Array) && destination.size == 4 &&
                        BlueJohtoBlackthornApproach.mid?(destination[0]) && destination[0] != city &&
                        destination[1, 3] == [8, 15, 8] && levers.is_a?(Array) && levers.size == 2 &&
                        bridges.is_a?(Array) && bridges.size == 2 &&
                        bridges.all? { |r| r.is_a?(Array) && r.size == 2 }
    ids = [*levers, *bridges.flatten, clair]
    return false unless ids.uniq.size == 7 && ids.all? { |i| i.is_a?(Integer) && i.positive? } &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add) &&
                        defined?(pbRgssExists?) && pbRgssExists?(format("Data/Map%03d.rxdata", destination[0]))
    proposal = [city, [door[0], door[1].dup.freeze].freeze, destination.dup.freeze, levers.dup.freeze,
                bridges.map { |row| row.dup.freeze }.freeze, clair].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_blackthorn_bridges, proc { |_scene, _change| sync })
    true
  end

  def self.active?
    !!(@binding && BlueJohtoBlackthornApproach.arrived? && BlueJohtoBlackthorn.seven_badges?)
  end

  def self.flags
    return nil unless @binding
    local = BlueJohtoBlackthorn.progress
    local if local.is_a?(Hash)
  end

  def self.receipt(flags)
    return nil unless flags
    return {} unless flags.key?(KEY)
    data = flags[KEY]
    return nil unless data.is_a?(Hash) && data["entered"] == true && data.keys.all? { |key| FIELDS.include?(key) }
    positions = data.fetch("positions", DEFAULT)
    n = data.fetch("bridges", 0)
    return nil unless positions.is_a?(Array) && positions.size == 2 &&
                      positions.all? { |x| x.is_a?(Integer) && [0, 1].include?(x) } &&
                      n.is_a?(Integer) && (0..2).cover?(n) && positions.first(n) == TARGET.first(n)
    return nil if data.key?("clair_won") && (data["clair_won"] != true || n != 2)
    data
  end

  def self.actor(map_id, key, id, point = nil)
    return nil unless $game_map && $game_map.map_id == map_id
    event = $game_map.events[id]
    return nil unless event && event.respond_to?(:name) && event.name == PREFIX + key
    return nil if point && [event.x, event.y] != point
    event
  end

  def self.gym_event(key, id, point)
    actor(@binding[2][0], key, id, point)
  end

  def self.at?(point)
    $game_player && [$game_player.x, $game_player.y] == point
  end

  def self.facing?(actor)
    return false unless actor && $game_player
    offset = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    offset && [$game_player.x + offset[0], $game_player.y + offset[1]] == [actor.x, actor.y]
  end

  def self.debug_shortcut?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.enter
    return false unless active? && !@in_flight && !debug_shortcut?
    city, (event, point), goal = @binding
    return false unless actor(city, "ENTER", event, point) && at?(point) &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    local = flags
    data = receipt(local)
    return false unless data && !local.frozen?
    entered = false
    @in_flight = true
    begin
      pbFadeOutIn do
        next unless active? && flags.equal?(local) && actor(city, "ENTER", event, point) && at?(point)
        BlueRegionTravel.move_to(goal)
        next unless $game_map && $game_map.map_id == goal[0] && at?(goal[1, 2]) &&
                    flags.equal?(local) && active? && !local.frozen?
        after = receipt(local)
        next unless after
        local[KEY] = { "entered" => true } unless after["entered"]
        sync
        entered = true
      end
    ensure
      @in_flight = false
    end
    entered
  end

  def self.bridge_at(i, j)
    gym_event("BRIDGE#{i}_#{j}", @binding[4][i][j], LANES[i][j])
  end

  def self.sync
    return false unless @binding && $game_self_switches && $game_map && $game_map.map_id == @binding[2][0]
    data = receipt(flags)
    layout = data && data["entered"] && active? ? data.fetch("positions", DEFAULT) : [nil, nil]
    # Only the physically rotated side has a through-page; all other rail
    # tiles are solid even if a player uses Fly or resets the scene.
    LANES.each_index do |i|
      LANES[i].each_index do |j|
        event = bridge_at(i, j)
        next unless event
        id = [$game_map.map_id, event.id, "A"]
        open = layout[i] == j
        next if !!$game_self_switches[id] == open
        $game_self_switches[id] = open
        event.refresh if event.respond_to?(:refresh)
      end
    end
    true
  end

  def self.rotate(i)
    return false unless active? && i.is_a?(Integer) && (0..1).cover?(i) &&
                        facing?(gym_event("LEVER#{i}", @binding[3][i], LEVERS[i]))
    local = flags
    data = receipt(local)
    return false unless data && data["entered"] && !local.frozen?
    seen = data.fetch("bridges", 0)
    return false unless seen >= i
    if seen > i
      pbMessage(_INTL("O encaixe já está travado nesta posição segura."))
      return true
    end
    return false unless [0, 1].all? { |side| bridge_at(i, side) }
    layout = data.fetch("positions", DEFAULT).dup
    layout[i] = 1 - layout[i]
    local[KEY] = data.merge("positions" => layout)
    sync
    pbMessage(_INTL("A plataforma girou para o lado {1}.", layout[i] == 0 ? _INTL("oeste") : _INTL("leste")))
    true
  end

  def self.cross(i, j)
    return false unless active? && i.is_a?(Integer) && (0..1).cover?(i) && j == TARGET[i] &&
                        !debug_shortcut? && bridge_at(i, j) && at?(LANES[i][j]) && $game_player.direction == 8 &&
                        $game_self_switches && $game_self_switches[[$game_map.map_id, @binding[4][i][j], "A"]] == true
    local = flags
    data = receipt(local)
    return false unless data && data["entered"] && data.fetch("bridges", 0) == i &&
                        data.fetch("positions", DEFAULT)[i] == j && !local.frozen?
    local[KEY] = data.merge("bridges" => i + 1)
    true
  end

  def self.clair_won?
    return false unless active?
    data = receipt(flags)
    !!(data && data["clair_won"])
  end

  def self.clair_difficulty
    defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3 ? 1 : 0
  end

  def self.clair_battle_ready?(version)
    return false unless !debug_shortcut? && defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:try_get) &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        $player && $player.party.any? { |p| p && p.respond_to?(:able?) && p.able? } &&
                        $game_temp && !$game_temp.in_battle && !$game_temp.waiting_trainer &&
                        $game_temp.battle_rules.is_a?(Hash) && $game_temp.battle_rules.empty? &&
                        $PokemonGlobal && !$PokemonGlobal.partner
    native = GameData::Trainer.try_get(TRAINER, "Clair", version)
    native && native.id == [TRAINER, "Clair", version]
  end

  def self.challenge
    return false unless active? && !@in_flight && !debug_shortcut?
    ev = gym_event("CLAIR", @binding[5], CLAIR_AT)
    return false unless facing?(ev)
    local = flags
    data = receipt(local)
    return false unless data && data["entered"] && data["bridges"] == 2 && !local.frozen?
    if data["clair_won"]
      pbMessage(_INTL("Clair: Já reconheci sua vitória na batalha. A saída continua livre."))
      return true
    end
    # Preserve a legitimately earned legacy badge; don't infer a new
    # authored victory or replay it to manufacture a later quest receipt.
    return false if BlueJohtoBlackthorn.rising_earned?
    version = clair_difficulty
    return false unless clair_battle_ready?(version)
    @in_flight = true
    begin
      return false unless pbConfirmMessage(_INTL("Enfrentar Clair?")) && active? &&
                          flags.equal?(local) && receipt(local).equal?(data) && !local.frozen? &&
                          gym_event("CLAIR", @binding[5], CLAIR_AT).equal?(ev) && facing?(ev) &&
                          !BlueJohtoBlackthorn.rising_earned? && clair_difficulty == version &&
                          clair_battle_ready?(version)
      # Isolated actor: do not let the generic engine wrapper queue or
      # merge a second trainer into this proof of Clair's victory.
      outcome = TrainerBattle.start_core(TRAINER, "Clair", version)
      return false unless outcome.instance_of?(Integer) && outcome == 1 &&
                          active? && flags.equal?(local) && receipt(local).equal?(data) && !local.frozen? &&
                          gym_event("CLAIR", @binding[5], CLAIR_AT).equal?(ev) && facing?(ev) &&
                          !BlueJohtoBlackthorn.rising_earned? && clair_difficulty == version
      local[KEY] = data.merge("clair_won" => true)
      pbMessage(_INTL("Clair: Você venceu. A batalha sozinha não encerra a avaliação do nosso clã."))
      true
    ensure
      @in_flight = false
    end
  end
end
