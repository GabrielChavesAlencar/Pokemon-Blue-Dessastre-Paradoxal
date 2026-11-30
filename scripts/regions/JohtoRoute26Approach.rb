# J18.2 source-only rest and approach. No Victory Road or League gate yet.
module BlueJohtoRoute26Approach
  KEY = "route26_reception_authored_v1".freeze
  PREFIX = "JH_J18_ROUTE26_".freeze
  VISITS = %w[route rest reception].freeze

  def self.register(links, healer, guard)
    return false unless defined?(BlueJohtoTohjoFalls) && defined?(BlueJohtoLeague) &&
                        links.is_a?(Array) && links.size == 3 && links.all? { |row|
      row.is_a?(Array) && row.size == 4 && BlueJohtoTohjoFalls.mid?(row[0]) &&
        row[1].is_a?(Integer) && row[1].positive? && BlueJohtoTohjoFalls.point?(row[2]) &&
        row[3].is_a?(Array) && row[3].size == 4 && BlueJohtoTohjoFalls.mid?(row[3][0]) &&
        BlueJohtoTohjoFalls.point?(row[3][1, 2]) && [2, 4, 6, 8].include?(row[3][3])
    }
    maps = [links[0][0], *links.map { |row| row[3][0] }]
    return false unless maps.uniq.size == 4 && links.map(&:first) == [maps[0], maps[1], maps[1]] &&
                        links[0][2] == [7, 2] && links[1][3][1, 3] == [6, 5, 8] &&
                        links[2][3][1, 3] == [7, 5, 8] &&
                        links[1][1] != links[2][1] && links[1][2] != links[2][2]
    return false unless [healer, guard].all? { |id| id.is_a?(Integer) && id.positive? } &&
                        defined?(pbRgssExists?) && maps.all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) }
    proposal = [links.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze, healer, guard].freeze
    return @binding == proposal if @binding
    @binding = proposal
    true
  end

  def self.active?
    !!(@binding && BlueJohtoTohjoFalls.crossed? && BlueJohtoLeague.eight_badges?)
  end

  def self.flags
    BlueJohtoLeague.progress if @binding
  end

  def self.receipt(local)
    return nil unless local.is_a?(Hash)
    return {} unless local.key?(KEY)
    data = local[KEY]
    return nil unless data.is_a?(Hash) && data["route"] == true &&
                      data.all? { |name, value| VISITS.include?(name) && value == true }
    data
  end

  def self.reception_reached?
    return false unless active?
    data = receipt(flags)
    !!(data && data["reception"])
  end

  def self.reception_map?(id)
    !!(@binding && @binding[0][2][3][0] == id)
  end

  def self.debug?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.actor(id, room, name)
    return nil unless $game_map && $game_map.map_id == room
    event = $game_map.events[id]
    event if event && event.respond_to?(:name) && event.name == PREFIX + name
  end

  def self.on_gate?(i)
    map, id, xy, _ = @binding[0][i]
    event = actor(id, map, "GO#{i}")
    event && $game_player && [event.x, event.y] == xy && [$game_player.x, $game_player.y] == xy
  end

  def self.enter(i)
    return false unless active? && i.is_a?(Integer) && (0..2).cover?(i) && !@transferring &&
                        !debug? && on_gate?(i) && (i != 0 || BlueJohtoTohjoFalls.scope?) &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    local = flags
    data = receipt(local)
    return false unless data && !local.frozen? && (i == 0 || data["route"])
    goal = @binding[0][i][3]
    ok = false
    @transferring = true
    begin
      pbFadeOutIn do
        next unless active? && on_gate?(i) && flags.equal?(local)
        BlueRegionTravel.move_to(goal)
        next unless active? && $game_map && $game_player && flags.equal?(local) && !local.frozen? &&
                    [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal
        now = receipt(local)
        next unless now && (i == 0 || now["route"])
        local[KEY] = now.merge(VISITS[i] => true) unless now[VISITS[i]]
        ok = true
      end
    ensure
      @transferring = false
    end
    ok
  end

  def self.facing?(event, exact)
    return false unless event && $game_player && [event.x, event.y] == exact
    delta = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    delta && [$game_player.x + delta[0], $game_player.y + delta[1]] == exact
  end

  def self.rest
    return false unless active? && @binding && !@serving && $player && !$player.party.empty? &&
                        $player.respond_to?(:heal_party)
    local = flags
    data = receipt(local)
    id, map = @binding[1], @binding[0][1][3][0]
    nurse = actor(id, map, "HEALER")
    return false unless data && data["rest"] && facing?(nurse, [6, 2])
    traveler = $player
    @serving = true
    begin
      return false unless pbConfirmMessage(_INTL("Moradora: Quer descansar e recuperar sua equipe?"))
      return false unless active? && flags.equal?(local) && receipt(local).equal?(data) &&
                          $player.equal?(traveler) && actor(id, map, "HEALER").equal?(nurse) &&
                          facing?(nurse, [6, 2])
      # Do not call pbSetPokemonCenter or change a respawn/Fly point.
      traveler.heal_party
      pbMessage(_INTL("Moradora: Sua equipe descansou. A saída para a Rota 26 está livre."))
      true
    ensure
      @serving = false
    end
  end

  def self.information
    return false unless reception_reached? && @binding
    guard = actor(@binding[2], @binding[0][2][3][0], "GUARD")
    return false unless facing?(guard, [6, 2])
    pbMessage(_INTL("Guarda: Você chegou à recepção da Victory Road. A passagem em frente está fechada. A saída ao sul leva de volta à Rota 26."))
    true
  end
end
