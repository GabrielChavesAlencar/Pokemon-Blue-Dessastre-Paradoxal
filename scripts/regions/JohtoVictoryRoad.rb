# J18.3. Local authored Victory Road and Silver only, not an Indigo gate.
module BlueJohtoVictoryRoad
  KEY = "johto_victory_road_authored_v1".freeze
  PREFIX = "JH_J18_VICTORY_ROAD_".freeze
  SILVER = :BLUE_JOHTO_VICTORY_ROAD_SILVER_AUTHORED
  POINT = [8, 6].freeze
  STEPS = %w[gallery inner silver].freeze

  def self.register(gates, silver)
    return false unless defined?(BlueJohtoRoute26Approach) && defined?(BlueJohtoTohjoFalls) &&
                        defined?(BlueJohtoLeague) && gates.is_a?(Array) && gates.size == 2 &&
                        gates.all? { |a|
      a.is_a?(Array) && a.size == 4 && BlueJohtoTohjoFalls.mid?(a[0]) &&
        a[1].is_a?(Integer) && a[1].positive? && BlueJohtoTohjoFalls.point?(a[2]) &&
        a[3].is_a?(Array) && a[3].size == 4 && BlueJohtoTohjoFalls.mid?(a[3][0]) &&
        BlueJohtoTohjoFalls.point?(a[3][1, 2]) && a[3][3] == 8
    }
    rooms = [gates[0][0], *gates.map { |a| a[3][0] }]
    return false unless rooms.uniq.size == 3 && BlueJohtoRoute26Approach.reception_map?(rooms[0]) &&
                        gates[1][0] == rooms[1] && gates[0][2] == [1, 1] && gates[1][2] == [14, 4] &&
                        gates[0][3][1, 2] == [3, 12] && gates[1][3][1, 2] == [8, 13] &&
                        silver.is_a?(Integer) && silver.positive? && defined?(pbRgssExists?) &&
                        rooms.all? { |mid| pbRgssExists?(format("Data/Map%03d.rxdata", mid)) } &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    data = gates.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze
    proposal = [data, silver].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_victory_road_silver,
                      proc { |_scene, _change| sync })
    true
  end

  def self.active?
    !!(@binding && BlueJohtoRoute26Approach.reception_reached? && BlueJohtoLeague.eight_badges?)
  end

  def self.flags
    BlueJohtoLeague.progress if @binding
  end

  def self.receipt(local)
    return nil unless local.is_a?(Hash)
    return {} unless local.key?(KEY)
    state = local[KEY]
    return nil unless state.is_a?(Hash) && state.values.all? { |v| v == true } &&
                      state.keys.sort_by(&:to_s) == STEPS.first(state.size).sort
    state
  end

  def self.silver_defeated?
    return false unless active?
    data = receipt(flags)
    !!(data && data["silver"])
  end

  def self.debug?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.actor(map_id, id, name, at)
    return nil unless $game_map && $game_map.map_id == map_id
    ev = $game_map.events[id]
    ev if ev && ev.respond_to?(:name) && ev.name == PREFIX + name && [ev.x, ev.y] == at
  end

  def self.on_gate?(i)
    map, id, at, _ = @binding[0][i]
    actor(map, id, "GO#{i}", at) && $game_player && [$game_player.x, $game_player.y] == at
  end

  def self.enter(i)
    return false unless active? && i.is_a?(Integer) && [0, 1].include?(i) && on_gate?(i) && !@busy && !debug? &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    local = flags
    entry = receipt(local)
    return false unless entry && !local.frozen? && (i == 0 || entry["gallery"])
    goal = @binding[0][i][3]
    arrived = false
    @busy = true
    begin
      pbFadeOutIn do
        next unless active? && flags.equal?(local) && on_gate?(i)
        BlueRegionTravel.move_to(goal)
        next unless active? && $game_map && $game_player &&
                    [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal &&
                    flags.equal?(local) && !local.frozen?
        after = receipt(local)
        next unless after && (i == 0 || after["gallery"])
        local[KEY] = after.merge(STEPS[i] => true) unless after[STEPS[i]]
        arrived = true
      end
    ensure
      @busy = false
    end
    arrived
  end

  def self.silver_actor
    return nil unless @binding
    actor(@binding[0][1][3][0], @binding[1], "SILVER", POINT)
  end

  def self.facing?(ev)
    return false unless ev && $game_player
    delta = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    delta && [$game_player.x + delta[0], $game_player.y + delta[1]] == POINT
  end

  def self.sync
    ev = silver_actor
    return false unless ev && $game_self_switches
    # Preserve an already legitimately cleared local route on this map
    # even if the prerequisite modules temporarily fail to load; egress
    # additionally has its own unconditional native return in each sector.
    data = receipt(flags)
    wanted = !!(data && data["silver"])
    key = [$game_map.map_id, @binding[1], "A"]
    if !!$game_self_switches[key] != wanted
      $game_self_switches[key] = wanted
      ev.refresh if ev.respond_to?(:refresh)
    end
    true
  end

  def self.silver_battle_ready?(version)
    return false unless !debug? && defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:try_get) &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        $player && $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? } &&
                        $game_temp && !$game_temp.in_battle && !$game_temp.waiting_trainer &&
                        $game_temp.battle_rules.is_a?(Hash) && $game_temp.battle_rules.empty? &&
                        $PokemonGlobal && !$PokemonGlobal.partner
    native = GameData::Trainer.try_get(SILVER, "Silver", version)
    native && native.id == [SILVER, "Silver", version]
  end

  def self.challenge
    ev = silver_actor
    return false unless active? && !@busy && facing?(ev) && !debug?
    local = flags
    data = receipt(local)
    return false unless data && data["inner"] && !data["silver"] && !local.frozen?
    base = BlueJohtoPilot.rival_version if defined?(BlueJohtoPilot) && BlueJohtoPilot.respond_to?(:rival_version)
    return false unless [0, 1, 2].include?(base)
    version = base + (defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3 ? 3 : 0)
    return false unless silver_battle_ready?(version)
    @busy = true
    begin
      return false unless pbConfirmMessage(_INTL("Silver quer enfrentar você antes do fim da caverna. Aceita?")) && !debug?
      return false unless active? && flags.equal?(local) && receipt(local).equal?(data) &&
                          silver_actor.equal?(ev) && facing?(ev) && silver_battle_ready?(version)
      # The boolean wrapper can store/merge another nearby trainer. This
      # fixed actor needs exactly the single native v21.1 result instead.
      outcome = TrainerBattle.start_core(SILVER, "Silver", version)
      return false unless outcome.instance_of?(Integer) && outcome == 1
      return false unless active? && flags.equal?(local) && !local.frozen? && receipt(local).equal?(data) &&
                          silver_actor.equal?(ev) && facing?(ev)
      local[KEY] = data.merge("silver" => true)
      sync
      pbMessage(_INTL("Silver: Você venceu. Vou deixar a passagem da caverna livre."))
      true
    ensure
      @busy = false
    end
  end
end
