# Optional J19.2 only. Observe genuine arrivals and Surf; no save or loot fields.
module BlueJohtoUnionDepths
  PREFIX = "JH_J19_UNION_DEPTHS_".freeze

  def self.point?(p)
    p.is_a?(Array) && p.size == 2 && p.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.goal?(p)
    p.is_a?(Array) && p.size == 4 && point?(p[1, 2]) && [2, 4, 6, 8].include?(p[3])
  end

  def self.register(common, stairs, shores)
    return false unless common.is_a?(Array) && common.size == 2 && common.all? { |row|
      row.is_a?(Array) && row.size == 5 && row[1].is_a?(Integer) && row[1].positive? &&
        row[2].is_a?(String) && row[2].match?(/\A[A-Za-z0-9_. ()-]{1,100}\z/) && point?(row[3]) &&
        row[4].is_a?(Array) && row[4].size == 3 && goal?([631, *row[4]])
    } && common.map(&:first) == [629, 630]
    return false unless stairs.is_a?(Array) && stairs.size == 2 && stairs.all? { |row|
      row.is_a?(Array) && row.size == 4 && row[1].is_a?(Integer) && row[1].positive? &&
        point?(row[2]) && goal?(row[3])
    } && stairs.map(&:first) == [631, 632] && stairs.map { |row| row[3][0] } == [632, 633]
    return false unless shores.is_a?(Array) && shores.size == 2 && shores.all? { |shore|
      shore.is_a?(Array) && shore.size == 2 && shore.all? { |pt| point?(pt) } && direction(*shore)
    } && shores.flatten(1).uniq.size == 4
    return false unless defined?(BlueJohtoPilot) && defined?(BlueJohtoDanceTheater) &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add) &&
                        defined?(pbRgssExists?) && (629..633).all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) }
    origins = common.map { |m, id, n, p, g| [m, id, n.dup.freeze, p.dup.freeze, g.dup.freeze].freeze }.freeze
    moves = stairs.map { |m, id, p, g| [m, id, p.dup.freeze, g.dup.freeze].freeze }.freeze
    wet = shores.map { |rail| rail.map { |p| p.dup.freeze }.freeze }.freeze
    plan = [origins, moves, wet].freeze
    return @binding == plan if @binding
    @binding = plan
    EventHandlers.add(:on_enter_map, :blue_johto_union_origin,
                      proc { |old| note_transfer(old) })
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_union_landing,
                      proc { |scene, changed| check_landing(scene, changed) })
    EventHandlers.add(:on_step_taken, :blue_johto_union_surf,
                      proc { |actor| track_surf(actor) })
    true
  end

  def self.position
    [$game_player.x, $game_player.y]
  end

  def self.direction(from, to)
    { [0, 1] => 2, [-1, 0] => 4, [1, 0] => 6, [0, -1] => 8 }[[to[0] - from[0], to[1] - from[1]]]
  end

  def self.context
    return nil unless @binding && defined?(BlueRegions) && $player && $game_player && $game_map
    return nil if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    record = BlueJohtoPilot.regional_state
    record if record && BlueRegions.local_achievements(record, "JOHTO").include?("ZEPHYR")
  end

  def self.same?(proof, owner)
    proof && owner && proof[0].equal?(owner) && proof[1].equal?($player) && proof[2].equal?($game_player)
  end

  def self.note_transfer(old)
    @arrival = nil
    @b2_visit = nil
    account = context
    return false unless account
    here = $game_map.map_id
    unless (631..633).cover?(here)
      @common = @wet = nil
      return false
    end
    return false unless here == 631 && $game_temp && [629, 630].include?(old)
    door = @binding[0].find { |row| row[0] == old }
    # Native command 201 must still be interpreted from the approved old
    # physical door; unlike a border connection, factory setup precedes moveto.
    requested = [$game_temp.player_new_x, $game_temp.player_new_y, $game_temp.player_new_direction]
    return false unless door && position == door[3] && requested == door[4] &&
                        $game_temp.player_new_map_id == 631 && $map_factory && $map_factory.respond_to?(:getMapNoAdd)
    previous = $map_factory.getMapNoAdd(old)
    event = previous && previous.events[door[1]]
    return false unless event && event.respond_to?(:name) && event.name == door[2] &&
                        [event.x, event.y] == door[3]
    @arrival = [account, $player, $game_player, door[4]]
    true
  end

  def self.check_landing(scene, changed)
    proof, @arrival = @arrival, nil
    return false unless changed && defined?(Scene_Map) && scene.is_a?(Scene_Map) &&
                        same?(proof, context) && $game_map.map_id == 631 &&
                        [*position, $game_player.direction] == proof[3]
    @common = proof.first(3)
    @wet = nil
    true
  end

  def self.surf_ready?
    return false unless $PokemonGlobal && BlueJohtoDanceTheater.field_surf_ready? &&
                        $player.respond_to?(:get_pokemon_with_move)
    member = $player.get_pokemon_with_move(:SURF)
    !!(member && member.respond_to?(:able?) && member.able?)
  end

  def self.in_water?
    return false unless $PokemonGlobal && $PokemonGlobal.surfing && $game_player.respond_to?(:pbTerrainTag)
    tag = $game_player.pbTerrainTag
    tag && tag.respond_to?(:can_surf_freely) && tag.can_surf_freely
  end

  def self.track_surf(event)
    return false unless @binding && event.equal?($game_player) && $game_map && $game_map.map_id == 632
    owner = context
    return false unless same?(@common, owner) && surf_ready?
    near, far = @binding[2]
    if position == near[0] && !$PokemonGlobal.surfing
      @wet = :near_land
    elsif @wet == :near_land && position == near[1] && in_water? && $game_player.direction == direction(*near)
      @wet = :launched
    elsif @wet == :launched && position == far[1] && in_water?
      @wet = :far_water
    elsif @wet == :far_water && position == far[0] && !$PokemonGlobal.surfing &&
          $game_player.direction == direction(far[1], far[0])
      @wet = :crossed
    elsif @wet == :crossed
      @wet = nil if $PokemonGlobal.surfing
    elsif !(in_water? && [:launched, :far_water].include?(@wet))
      @wet = nil
    end
    true
  end

  def self.touch?(i)
    map, id, point, _ = @binding[1][i]
    return false unless $game_map && $game_map.map_id == map && $game_player && position == point
    actor = $game_map.events[id]
    actor && actor.respond_to?(:name) && actor.name == PREFIX + "DOWN#{i}" && [actor.x, actor.y] == point
  end

  # Read-only proof for later optional encounters; no save or new hook.
  def self.b2_arrived_from_reviewed_stairs?
    !!(@binding && @b2_visit && $game_map &&
       $game_map.map_id == @binding[1][1][3][0] && @b2_visit[3].equal?($game_map) &&
       same?(@b2_visit, context))
  end

  def self.down(i)
    return false unless @binding && i.is_a?(Integer) && [0, 1].include?(i) && !@moving &&
                        same?(@common, context) && touch?(i) &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    return false unless i == 0 || (@wet == :crossed && surf_ready? && !$PokemonGlobal.surfing)
    goal = @binding[1][i][3]
    @moving = true
    moved = false
    begin
      pbFadeOutIn do
        next unless same?(@common, context) && touch?(i) &&
                    (i == 0 || (@wet == :crossed && surf_ready? && !$PokemonGlobal.surfing))
        BlueRegionTravel.move_to(goal)
        next unless same?(@common, context) && $game_map &&
                    [$game_map.map_id, *position, $game_player.direction] == goal
        if i == 0
          @wet = nil
        else
          @b2_visit = [context, $player, $game_player, $game_map].freeze
        end
        moved = true
      end
    ensure
      @moving = false
    end
    moved
  end
end
