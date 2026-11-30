# Optional native observation only. Does not change map connections, top-level
# Surf methods, save fields, Tohjo event or unresolved guardian policy.
module BlueJohtoRoute27West
  TOHJO = "JH_J18_TOHJO_GO0".freeze

  def self.points?(list)
    list.is_a?(Array) && list.size == 2 && list.all? { |p| BlueJohtoTohjoFalls.point?(p) }
  end

  def self.vector(from, to)
    step = [to[0] - from[0], to[1] - from[1]]
    { [0, 1] => 2, [-1, 0] => 4, [1, 0] => 6, [0, -1] => 8 }[step]
  end

  def self.register(town, route, town_width, rows, west, east, tohjo)
    return false unless defined?(BlueJohtoTohjoFalls) && defined?(BlueJohtoPilot) &&
                        defined?(BlueJohtoLeague) && defined?(BlueJohtoDanceTheater) &&
                        defined?(BlueJohtoRadioFinale) && defined?(BlueJohtoDragonsDen) &&
                        (town == 600 || BlueJohtoTohjoFalls.mid?(town)) &&
                        BlueJohtoTohjoFalls.mid?(route) && town != route &&
                        town_width.is_a?(Integer) && town_width >= 2
    return false unless points?(west) && points?(east) && vector(*west) && vector(*east) &&
                        tohjo.is_a?(Array) && tohjo.size == 2 && tohjo[0].is_a?(Integer) && tohjo[0].positive? &&
                        BlueJohtoTohjoFalls.point?(tohjo[1])
    return false unless rows.is_a?(Array) && !rows.empty? && rows.all? { |row|
      BlueJohtoTohjoFalls.point?(row) && row[0] == row[1]
    } && rows.map(&:first).uniq.size == rows.size
    return false unless defined?(EventHandlers) && EventHandlers.respond_to?(:add) &&
                        defined?(pbRgssExists?) &&
                        [town, route].all? { |mid| pbRgssExists?(format("Data/Map%03d.rxdata", mid)) }
    config = [town, route, town_width, rows.map(&:first).sort.freeze,
              west.map { |p| p.dup.freeze }.freeze, east.map { |p| p.dup.freeze }.freeze,
              [tohjo[0], tohjo[1].dup.freeze].freeze].freeze
    return @binding == config if @binding
    @binding = config
    EventHandlers.add(:on_step_taken, :blue_johto_west_surf_observer, proc { |e| note_step(e) })
    EventHandlers.add(:on_leave_map, :blue_johto_west_leave_observer, proc { |id, _map| leave(id) })
    EventHandlers.add(:on_enter_map, :blue_johto_west_enter_observer, proc { |old| arrive(old) })
    true
  end

  def self.context
    return nil unless @binding && !($DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL))
    region = BlueJohtoPilot.regional_state
    return nil unless region && region["johto_pilot"].is_a?(Hash) &&
                      BlueJohtoLeague.eight_badges? && BlueJohtoRadioFinale.restored? &&
                      BlueJohtoDragonsDen.earned_rising? && BlueJohtoDanceTheater.field_surf_ready? &&
                      $player && $PokemonGlobal && $game_player && $game_map
    helper = $player.get_pokemon_with_move(:SURF) if $player.respond_to?(:get_pokemon_with_move)
    return nil unless helper && helper.respond_to?(:able?) && helper.able?
    region
  end

  def self.matches?(phase, region)
    @witness && @witness[0] == phase && @witness[1].equal?(region) &&
      @witness[2].equal?($player) && @witness[3].equal?($game_player)
  end

  def self.remember(phase, region, detail = nil)
    @witness = [phase, region, $player, $game_player, detail]
  end

  def self.point
    [$game_player.x, $game_player.y]
  end

  def self.surfing?
    return false unless $PokemonGlobal && $PokemonGlobal.surfing == true &&
                        $game_player && $game_player.respond_to?(:pbTerrainTag)
    tag = $game_player.pbTerrainTag
    !!(tag && tag.respond_to?(:can_surf_freely) && tag.can_surf_freely)
  end

  def self.note_step(event)
    return false unless @binding && event.equal?($game_player)
    map = $game_map&.map_id
    return false unless @binding[0, 2].include?(map)
    region = context
    unless region
      @witness = nil
      return false
    end
    west, east = @binding[4], @binding[5]
    if map == @binding[0]
      if point == west[0] && !$PokemonGlobal.surfing
        remember(:land, region)
      elsif matches?(:land, region) && point == west[1] && surfing? &&
            $game_player.direction == vector(*west)
        remember(:water, region)
      elsif !matches?(:water, region) || !$PokemonGlobal.surfing
        @witness = nil
      end
    elsif matches?(:route_water, region)
      if point == east[0] && surfing?
        remember(:route_bank_water, region)
      elsif !$PokemonGlobal.surfing
        @witness = nil
      end
    elsif matches?(:route_bank_water, region)
      if point == east[1] && !$PokemonGlobal.surfing && $game_player.direction == vector(*east)
        remember(:walking_route, region)
      elsif !$PokemonGlobal.surfing || point != east[0]
        @witness = nil
      end
    elsif matches?(:walking_route, region) && $PokemonGlobal.surfing
      @witness = nil
    end
    true
  end

  def self.leave(destination)
    region = context
    y = $game_player&.y
    # Native MapFactory#setCurrentMap calls on_leave_map before changing
    # map/coordinates, and only when the origin is already out of bounds.
    # A regular event transfer from inside the origin cannot pass this.
    if region && $game_map.map_id == @binding[0] && destination == @binding[1] &&
       $game_map.width == @binding[2] && $game_player.x == @binding[2] && @binding[3].include?(y) &&
       $game_player.direction == 6 && $PokemonGlobal.surfing && matches?(:water, region)
      remember(:crossing, region, y)
      return true
    end
    @witness = nil
    false
  end

  def self.arrive(old_map)
    region = context
    if region && matches?(:crossing, region) && old_map == @binding[0] &&
       $game_map.map_id == @binding[1] && point == [0, @witness[4]] &&
       $game_player.direction == 6 && surfing?
      remember(:route_water, region)
      return true
    end
    @witness = nil
    false
  end

  # Read-only identity for the Tohjo registrar. It cannot register a route
  # or transfer on its own. Include both native banks to bind a durable
  # first-arrival receipt to this exact reviewed corridor.
  def self.identity_for(route, event_id, point)
    return nil unless @binding && @binding[1] == route && @binding[6] == [event_id, point]
    [@binding[0], route, event_id, *point, @binding[2], @binding[3].size,
     *@binding[3], *@binding[4].flatten, *@binding[5].flatten].freeze
  end

  def self.on_verified_tohjo_approach?
    region = context
    return false unless region && matches?(:walking_route, region) &&
                        $game_map.map_id == @binding[1] && !$PokemonGlobal.surfing && point == @binding[6][1]
    event = $game_map.events[@binding[6][0]]
    event && event.respond_to?(:name) && event.name == TOHJO && [event.x, event.y] == @binding[6][1]
  end
end
