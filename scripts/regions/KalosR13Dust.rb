# Source-only optional runtime. No global weather, terrain, clock or encounters are changed.
module BlueKalosR13Dust
  READY_FILE = "Data/blue-kalos-r13-dust-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_R13_DUST_V1_READY".freeze
  STEPS_TO_MOUND = 5
  MOUND_STEPS = 11
  DELTAS = [[1, 0], [0, 1], [-1, 0], [0, -1]].freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.install
    return false unless ready? && defined?(BlueKalosR13DustBindings::ZONES) &&
                        defined?(BlueKalosR13DustBindings::DIRTS)
    return true if @installed
    Game_Player.prepend(LocalGust)
    EventHandlers.add(:on_player_step_taken, :blue_kalos_r13_dust_step, proc { on_step($game_player) })
    EventHandlers.add(:on_frame_update, :blue_kalos_r13_dust_frame, proc { frame })
    @installed = true
  end

  def self.route_map
    return nil unless @installed && defined?(BlueKalosPowerPlant) && $game_map && $game_player
    state = BlueKalosPowerPlant.flags
    zones = BlueKalosR13DustBindings::ZONES[$game_map.map_id]
    state && zones ? [$game_map, state, zones] : nil
  end

  def self.zone(zones, point)
    return nil unless point
    zones.find { |l, t, r, b| point[0].between?(l, r) && point[1].between?(t, b) }
  end

  def self.gust_factor(from, to, type)
    return 1.0 unless Time.now.min % 20 < 10
    scope = route_map
    return 1.0 unless scope && zone(scope[2], from) && zone(scope[2], to)
    dx = to[0] - from[0]
    dy = to[1] - from[1]
    return 1.0 unless dx.abs + dy.abs == 1
    faster_bike = [:cycling, :cycling_fast].include?(type)
    return (faster_bike ? 2.4 : 1.75) if dx < 0
    return (faster_bike ? 1.55 : 1.25) if dy != 0
    1.0
  end

  module LocalGust
    def set_movement_type(type)
      result = super
      if [:walking, :running, :cycling, :cycling_fast].include?(type) &&
         moving? && !jumping? && !@move_route_forcing && @move_time &&
         @move_initial_x && @move_initial_y
        @move_time *= BlueKalosR13Dust.gust_factor([@move_initial_x, @move_initial_y], [@x, @y], type)
      end
      result
    end
  end

  def self.clear_sprite
    return unless @sprite
    bitmap = @sprite.bitmap
    @sprite.dispose
    bitmap.dispose if bitmap && !bitmap.disposed?
    @sprite = nil
  end

  def self.reset(scope)
    clear_sprite
    @map, @state = scope ? scope[0, 2] : [nil, nil]
    @last = @map && [$game_player.x, $game_player.y]
    @steps = 0
    @mound = @pending = nil
  end

  def self.distance(a, b)
    (a[0] - b[0]).abs + (a[1] - b[1]).abs
  end

  def self.open_tile?(point, rect)
    zone([rect], point) && !$game_map.events.values.any? { |event| event.at_coordinate?(*point) }
  end

  def self.spawn(rect, point)
    l, t, r, b = rect
    possible = (l..r).flat_map { |x| (t..b).map { |y| [x, y] } }
    possible.select! { |cell| distance(cell, point) >= 2 && open_tile?(cell, rect) }
    return if possible.empty?
    @mound = {position: possible.sample, rect: rect, life: MOUND_STEPS}
  end

  def self.forced_motion?(event)
    event.move_route_forcing || pbMapInterpreterRunning? ||
      ($PokemonGlobal && $PokemonGlobal.respond_to?(:forced_movement?) && $PokemonGlobal.forced_movement?)
  end

  def self.on_step(event)
    scope = route_map
    return unless scope && event.equal?($game_player)
    return reset(scope) if forced_motion?(event)
    reset(scope) unless @map.equal?(scope[0]) && @state.equal?(scope[1])
    point = [event.x, event.y]
    prior, @last = @last, point
    # No counting across teleport, script movement or a gap in notifications.
    return reset(scope) unless prior && distance(prior, point) == 1
    rect = zone(scope[2], point)
    unless rect
      @steps = 0
      @mound = nil
      @pending = nil
      return
    end
    return if @pending
    @mound = nil if @mound && @mound[:rect] != rect
    unless @mound
      @steps += 1
      if @steps >= STEPS_TO_MOUND
        @steps = 0
        spawn(rect, point)
      end
      return
    end
    position = @mound[:position]
    if position != point
      candidates = DELTAS.map { |dx, dy| [position[0] + dx, position[1] + dy] }
      candidates.select! { |cell| open_tile?(cell, rect) }
      if distance(position, point) <= 4
        candidates.select! { |cell| distance(cell, point) < distance(position, point) }
        @mound[:position] = candidates.min_by { |cell| distance(cell, point) } unless candidates.empty?
      elsif !candidates.empty?
        @mound[:position] = candidates.sample
      end
    end
    if @mound[:position] == point
      @pending = point
      @mound = nil
    else
      @mound[:life] -= 1
      @mound = nil if @mound[:life] <= 0
    end
  end

  def self.sprite
    return @sprite if @sprite && !@sprite.disposed?
    @sprite = Sprite.new
    @sprite.bitmap = Bitmap.new(20, 12)
    @sprite.z = 99
    @sprite
  end

  def self.render
    return clear_sprite unless @mound
    position = @mound[:position]
    sprite = self.sprite
    bitmap = sprite.bitmap
    bitmap.clear
    phase = (System.uptime * 8).to_i % 3
    bitmap.fill_rect(1, 9, 18, 2, Color.new(91, 63, 40, 160))
    bitmap.fill_rect(3 + phase, 5, 5, 3, Color.new(171, 113, 69, 208))
    bitmap.fill_rect(10 + phase, 3, 4, 3, Color.new(210, 164, 107, 224))
    bitmap.fill_rect(14 - phase, 7, 4, 2, Color.new(182, 120, 69, 224))
    x = (position[0] * Game_Map::REAL_RES_X - $game_map.display_x) / Game_Map::X_SUBPIXELS
    y = (position[1] * Game_Map::REAL_RES_Y - $game_map.display_y) / Game_Map::Y_SUBPIXELS
    sprite.x, sprite.y = x + 6, y + 15
  end

  def self.wild_mon
    roll = rand(100)
    BlueKalosR13DustBindings::DIRTS.each do |weight, mon, min_level, max_level|
      return [mon, rand(min_level..max_level)] if roll < weight
      roll -= weight
    end
    nil
  end

  def self.frame
    scope = route_map
    return reset(nil) if !scope && (@map || @sprite)
    return unless scope
    reset(scope) unless @map.equal?(scope[0]) && @state.equal?(scope[1])
    return reset(scope) if forced_motion?($game_player)
    unless $scene.is_a?(Scene_Map) && $game_temp && !$game_temp.in_menu && !$game_temp.in_mini_update
      return clear_sprite
    end
    render
    return unless @pending
    return if $game_player.moving? || $game_player.jumping? || $game_temp.player_transferring ||
              $game_temp.message_window_showing || pbMapInterpreterRunning?
    point, @pending = @pending, nil
    return unless point == [$game_player.x, $game_player.y] && zone(scope[2], point) &&
                  BlueKalosOpening.has_partner? && defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
                  defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                  !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty?
    selected = wild_mon
    return unless selected
    # Route dirt is contact-only and does not consult distance/Repel encounters.
    setBattleRule("single", "nopartner", "canRun", "cannotLose", "outcome", -1)
    begin
      WildBattle.start_core(*selected)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
  end
end
