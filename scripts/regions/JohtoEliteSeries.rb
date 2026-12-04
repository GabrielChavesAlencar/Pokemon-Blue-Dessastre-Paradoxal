# Physical J18.4 five-room series. Defeating Lance alone records no league
# completion and must never be interpreted as a Hall of Fame write.
module BlueJohtoEliteSeries
  KEY = "johto_elite_series_authored_v1".freeze
  PREFIX = "JH_J18_ELITE_SERIES_".freeze
  FIGHTERS = [
    ["Will", :BLUE_JOHTO_SERIES_WILL_AUTHORED].freeze,
    ["Koga", :BLUE_JOHTO_SERIES_KOGA_AUTHORED].freeze,
    ["Bruno", :BLUE_JOHTO_SERIES_BRUNO_AUTHORED].freeze,
    ["Karen", :BLUE_JOHTO_SERIES_KAREN_AUTHORED].freeze,
    ["Lance", :BLUE_JOHTO_SERIES_LANCE_AUTHORED].freeze
  ].freeze
  PT = [8, 5].freeze
  START = [8, 10, 8].freeze
  # Integer decisions returned by TrainerBattle.start_core in Essentials v21.1.
  BATTLE_WIN = 1
  BATTLE_RETRY = [2, 3, 5].freeze   # loss, flee, draw; neither abort nor wild capture

  def self.register(gates, actors)
    return false unless defined?(BlueJohtoTohjoFalls) && defined?(BlueJohtoVictoryRoad) &&
                        defined?(BlueJohtoLeague) && gates.is_a?(Array) && gates.size == FIGHTERS.size &&
                        gates.all? { |row|
      row.is_a?(Array) && row.size == 4 && BlueJohtoTohjoFalls.mid?(row[0]) &&
        row[1].is_a?(Integer) && row[1].positive? && BlueJohtoTohjoFalls.point?(row[2]) &&
        row[3].is_a?(Array) && row[3].size == 4 && BlueJohtoTohjoFalls.mid?(row[3][0]) &&
        row[3][1, 3] == START
    }
    return false unless actors.is_a?(Array) && actors.size == FIGHTERS.size &&
                        actors.all? { |id| id.is_a?(Integer) && id.positive? }
    mids = [gates[0][0], *gates.map { |r| r[3][0] }]
    return false unless mids.uniq.size == 6 && gates.map(&:first) == mids.first(5) && gates[0][2] == [8, 2] &&
                        (1..4).all? { |i| gates[i][2] == [8, 1] && gates[i][1] != actors[i - 1] } &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add) &&
                        defined?(pbRgssExists?) && mids.all? { |m| pbRgssExists?(format("Data/Map%03d.rxdata", m)) }
    normalized = gates.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze
    payload = [normalized, actors.dup.freeze].freeze
    return @binding == payload if @binding
    @binding = payload
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_elite_rooms, proc { |_scene, _changes| sync })
    true
  end

  def self.active?
    !!(@binding && BlueJohtoVictoryRoad.silver_defeated? && BlueJohtoLeague.eight_badges?)
  end

  def self.flags
    BlueJohtoLeague.progress if @binding
  end

  def self.receipt(local)
    return nil unless local.is_a?(Hash)
    return {} unless local.key?(KEY)
    data = local[KEY]
    return nil unless data.is_a?(Hash) && (data.keys - ["tier", "wins", "party"]).empty? &&
                      ["normal", "master"].include?(data["tier"]) && data["wins"].is_a?(Integer) &&
                      (0..FIGHTERS.size).cover?(data["wins"])
    return nil if data.key?("party") && (data["wins"] != FIGHTERS.size || !party_identity(data["party"]))
    data
  end

  def self.champion_defeated?
    return false unless active?
    data = receipt(flags)
    !!(data && data["wins"] == FIGHTERS.size)
  end

  # The Hall never substitutes the present party for a recorded Lance team.
  def self.party_identity(party)
    return nil unless defined?(Pokemon) && party.is_a?(Array) && (1..6).cover?(party.size)
    return nil unless party.all? { |mon| mon.is_a?(Pokemon) && mon.respond_to?(:personalID) &&
                                          mon.personalID.is_a?(Integer) && !mon.egg? }
    ids = party.map(&:personalID)
    ids if ids.uniq.size == ids.size
  end

  def self.party_snapshot(party)
    ids = party_identity(party)
    return nil unless ids
    copy = Marshal.load(Marshal.dump(party))
    copy if party_identity(copy) == ids && copy.zip(party).none? { |clone, src| clone.equal?(src) }
  rescue StandardError
    nil
  end

  def self.winning_party
    return nil unless champion_defeated?
    data = receipt(flags)
    party_snapshot(data["party"]) if data && data["party"]
  end

  def self.tier
    defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3 ? "master" : "normal"
  end

  def self.debug?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.actor(mid, id, name, xy)
    return nil unless $game_map && $game_map.map_id == mid
    ev = $game_map.events[id]
    ev if ev && ev.respond_to?(:name) && ev.name == PREFIX + name && [ev.x, ev.y] == xy
  end

  def self.on_gate?(i)
    mid, id, xy, _ = @binding[0][i]
    actor(mid, id, "GO#{i}", xy) && $game_player && [$game_player.x, $game_player.y] == xy
  end

  def self.fighter(i)
    actor(@binding[0][i][3][0], @binding[1][i], FIGHTERS[i][0], PT)
  end

  def self.facing?(ev)
    return false unless ev && $game_player
    delta = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    delta && [$game_player.x + delta[0], $game_player.y + delta[1]] == PT
  end

  def self.sync
    return false unless @binding && $game_map && $game_self_switches && $game_player
    i = @binding[0].index { |r| r[3][0] == $game_map.map_id }
    return false unless i && (ev = fighter(i))
    data = receipt(flags)
    open = !!(data && data.fetch("wins", 0) > i)
    seq = [$game_map.map_id, ev.id, "A"]
    if !!$game_self_switches[seq] != open
      # Never turn an actor solid on top of the player while recovering from a load.
      return false if !open && [$game_player.x, $game_player.y] == PT
      $game_self_switches[seq] = open
      ev.refresh if ev.respond_to?(:refresh)
    end
    true
  end

  def self.allowed?(i, data)
    return true if i == 0
    data.fetch("wins", 0) >= i && (data["wins"] == FIGHTERS.size || data["tier"] == tier)
  end

  def self.enter(i)
    return false unless active? && i.is_a?(Integer) && (0...FIGHTERS.size).cover?(i) && !@busy && !debug? &&
                        on_gate?(i) && defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    local = flags
    data = receipt(local)
    return false unless data && !local.frozen? && allowed?(i, data)
    goal = @binding[0][i][3]
    reached = false
    @busy = true
    begin
      pbFadeOutIn do
        next unless active? && flags.equal?(local) && on_gate?(i)
        BlueRegionTravel.move_to(goal)
        next unless active? && flags.equal?(local) && !local.frozen? && $game_map && $game_player &&
                    [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal
        after = receipt(local)
        next unless after && allowed?(i, after)
        # Retreat is always available. Physical re-entry at Will restarts
        # an unfinished attempt only; a cleared series is never replayed here.
        if i == 0 && after["wins"] != FIGHTERS.size
          local[KEY] = { "tier" => tier, "wins" => 0 }
          sync
        end
        reached = true
      end
    ensure
      @busy = false
    end
    reached
  end

  def self.snapshot_valid?(local, data)
    active? && flags.equal?(local) && !local.frozen? && receipt(local).equal?(data)
  end

  def self.restart_after_loss(local, data)
    return false unless snapshot_valid?(local, data)
    local[KEY] = { "tier" => data["tier"], "wins" => 0 }
    pbMessage(_INTL("A tentativa terminou. O desafio volta ao início, com Will."))
    goal = @binding[0][0][3]
    if active? && flags.equal?(local) && defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
      pbFadeOutIn { BlueRegionTravel.move_to(goal) }
    end
    sync
    true
  end

  def self.native_ready?(who, type, variant)
    return false unless !debug? && defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:try_get) &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        respond_to?(:setBattleRule, true) && $player &&
                        $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? } &&
                        $game_temp && !$game_temp.in_battle && !$game_temp.waiting_trainer &&
                        $game_temp.battle_rules.is_a?(Hash) && $game_temp.battle_rules.empty? &&
                        $PokemonGlobal && !$PokemonGlobal.partner
    native = GameData::Trainer.try_get(type, who, variant)
    native && native.id == [type, who, variant]
  end

  def self.same_bout?(i, local, data, opponent, entrant, avatar)
    snapshot_valid?(local, data) && data["tier"] == tier && $player.equal?(entrant) &&
      $game_player.equal?(avatar) && fighter(i).equal?(opponent) && facing?(opponent)
  end
  private_class_method :same_bout?

  def self.challenge(i)
    return false unless active? && i.is_a?(Integer) && (0...FIGHTERS.size).cover?(i) && !@busy && !debug?
    ev = fighter(i)
    local = flags
    data = receipt(local)
    return false unless facing?(ev) && data && !local.frozen? && data["wins"] == i && data["tier"] == tier
    who, type = FIGHTERS[i]
    version = data["tier"] == "master" ? 1 : 0
    return false unless native_ready?(who, type, version)
    entrant, avatar = $player, $game_player
    @busy = true
    begin
      return false unless pbConfirmMessage(_INTL("Enfrentar {1} no desafio da Elite de Johto?", who)) && !debug?
      return false unless same_bout?(i, local, data, ev, entrant, avatar) && native_ready?(who, type, version)
      is_lance = i + 1 == FIGHTERS.size
      ids = party_identity(entrant.pokemon_party) if is_lance && entrant.respond_to?(:pokemon_party)
      return false if is_lance && !ids
      temp = $game_temp
      rules = temp.battle_rules
      # Preserve the existing local retry. Restore only the rule we added
      # if the native battle exits before it consumes the pending rules.
      begin
        setBattleRule("canlose")
        outcome = TrainerBattle.start_core(type, who, version)
      ensure
        if $game_temp.equal?(temp) && temp.battle_rules.equal?(rules) && rules["canLose"] == true
          rules.delete("canLose")
        end
      end
      return false unless outcome.instance_of?(Integer) && same_bout?(i, local, data, ev, entrant, avatar)
      if BATTLE_RETRY.include?(outcome)
        restart_after_loss(local, data)
        return false
      end
      return false unless outcome == BATTLE_WIN
      victory = { "tier" => data["tier"], "wins" => i + 1 }
      if is_lance
        party = party_snapshot(entrant.pokemon_party) if $player.equal?(entrant)
        unless party && party_identity(party) == ids
          pbMessage(_INTL("A equipe vencedora não pôde ser registrada. O salão permanece fechado."))
          return false
        end
        victory["party"] = party
      end
      local[KEY] = victory
      sync
      if i + 1 == FIGHTERS.size
        pbMessage(_INTL("Lance: Você venceu nossa série de Johto. A saída lateral continua livre."))
      else
        pbMessage(_INTL("{1}: Pode seguir para o próximo salão.", who))
      end
      true
    ensure
      @busy = false
    end
  end
end
