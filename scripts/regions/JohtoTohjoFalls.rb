# Isolated J18.1 Tohjo Falls material. No league, guardian or New Bark hook.
module BlueJohtoTohjoFalls
  KEY = "tohjo_falls_authored_v1".freeze
  WEST_KEY = "tohjo_verified_west_approach_v1".freeze
  PREFIX = "JH_J18_TOHJO_GO".freeze
  MOVE = :WATERFALL
  FOOT = [8, 8].freeze
  TRACK = [7, 6, 5, 4, 3].freeze
  PROGRESS = %w[foyer falls crossed].freeze

  module NativeDirect
    def pbWaterfall(*args, &block)
      return super unless BlueJohtoTohjoFalls.scope?
      actor = BlueJohtoTohjoFalls.member
      return false unless BlueJohtoTohjoFalls.confirm(actor)
      BlueJohtoTohjoFalls.use(actor)
    end

    def pbAscendWaterfall(*args, &block)
      return super unless BlueJohtoTohjoFalls.scope?
      return false unless BlueJohtoTohjoFalls.native_start_allowed?
      super
    end
    private :pbWaterfall, :pbAscendWaterfall
  end

  module NativeMenu
    def triggerCanUseMove(move, pokemon, show_message)
      return super unless move == :WATERFALL && BlueJohtoTohjoFalls.scope?
      BlueJohtoTohjoFalls.can_use?(pokemon, show_message)
    end

    def triggerConfirmUseMove(move, pokemon)
      return super unless move == :WATERFALL && BlueJohtoTohjoFalls.scope?
      BlueJohtoTohjoFalls.confirm(pokemon)
    end

    def triggerUseMove(move, pokemon)
      return super unless move == :WATERFALL && BlueJohtoTohjoFalls.scope?
      BlueJohtoTohjoFalls.use(pokemon)
    end
  end

  def self.mid?(value)
    value.is_a?(Integer) && (1..999).cover?(value) && !(600..699).cover?(value)
  end

  def self.point?(pt)
    pt.is_a?(Array) && pt.size == 2 && pt.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.register(links, require_verified_west = false)
    return false unless require_verified_west == true || require_verified_west == false
    return false unless links.is_a?(Array) && links.size == 2 && links.all? { |row|
      row.is_a?(Array) && row.size == 4 && mid?(row[0]) && row[1].is_a?(Integer) && row[1].positive? &&
        point?(row[2]) && row[3].is_a?(Array) && row[3].size == 4 && mid?(row[3][0]) &&
        point?(row[3][1, 2]) && row[3][3] == 8
    }
    all = [links[0][0], links[0][3][0], links[1][3][0]]
    return false unless all.uniq.size == 3 && links[1][0] == all[1] &&
                        links[0][3][1, 3] == [7, 8, 8] && links[1][3][1, 3] == [8, 12, 8]
    return false unless defined?(BlueJohtoLeague) && defined?(BlueJohtoRadioFinale) &&
                        defined?(BlueJohtoDragonsDen) && defined?(BlueJohtoIceDepths) &&
                        defined?(BlueJohtoDanceTheater) && defined?(HiddenMoveHandlers) &&
                        defined?(pbWaterfall) && defined?(pbAscendWaterfall) &&
                        [:triggerCanUseMove, :triggerConfirmUseMove, :triggerUseMove].all? { |m|
                          HiddenMoveHandlers.respond_to?(m)
                        } && defined?(pbRgssExists?) &&
                        all.all? { |mid| pbRgssExists?(format("Data/Map%03d.rxdata", mid)) } &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    west = nil
    if require_verified_west
      return false unless defined?(BlueJohtoRoute27West) && BlueJohtoRoute27West.respond_to?(:identity_for)
      west = BlueJohtoRoute27West.identity_for(*links[0].first(3))
      return false unless west
    end
    chosen = links.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze
    return @binding == chosen && @west_identity == west if @binding
    @binding = chosen
    @west_identity = west
    HiddenMoveHandlers.singleton_class.prepend(NativeMenu)
    Object.prepend(NativeDirect)
    EventHandlers.add(:on_step_taken, :blue_johto_tohjo_physical_cross,
                      proc { |event| step(event) })
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_tohjo_clear_pending_cross,
                      proc { |_scene, _change| @witness = nil unless scope? })
    true
  end

  def self.active?
    !!(@binding && BlueJohtoLeague.eight_badges? && BlueJohtoRadioFinale.restored? &&
       BlueJohtoDragonsDen.earned_rising?)
  end

  def self.scope?
    !!(@binding && $game_map && $game_map.map_id == @binding[1][3][0] && BlueJohtoLeague.record)
  end

  def self.flags
    BlueJohtoLeague.progress if @binding
  end

  def self.receipt(local)
    return nil unless local.is_a?(Hash)
    return {} unless local.key?(KEY)
    entry = local[KEY]
    return nil unless entry.is_a?(Hash) && entry.values.all? { |x| x == true } &&
                      entry.keys.sort_by(&:to_s) == PROGRESS.first(entry.size).sort
    entry
  end

  def self.crossed?
    return false unless active?
    local = flags
    entry = receipt(local)
    !!(entry && entry["crossed"] && west_ready?(local))
  end

  def self.west_ready?(local)
    !@west_identity || (local.is_a?(Hash) && local[WEST_KEY] == @west_identity)
  end

  def self.west_at_gate?
    !!(@west_identity && BlueJohtoRoute27West.on_verified_tohjo_approach?)
  end

  def self.debug?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.on_gate?(i)
    origin, event_id, at, _ = @binding[i]
    return false unless $game_map && $game_map.map_id == origin && $game_player &&
                        [$game_player.x, $game_player.y] == at
    actor = $game_map.events[event_id]
    actor && actor.respond_to?(:name) && actor.name == PREFIX + i.to_s && [actor.x, actor.y] == at
  end

  def self.enter(i)
    return false unless active? && i.is_a?(Integer) && [0, 1].include?(i) && on_gate?(i) &&
                        !@busy && !debug? && defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    local = flags
    saved = receipt(local)
    return false unless saved && !local.frozen? && (i == 0 || saved["foyer"])
    first_west = !west_ready?(local)
    if first_west && !(i == 0 && west_at_gate?)
      pbMessage(_INTL("Chegue à entrada de Tohjo depois de atravessar a Rota 27 usando Surf desde New Bark.")) if i == 0
      return false
    end
    goal = @binding[i][3]
    completed = false
    @busy = true
    begin
      pbFadeOutIn do
        next unless active? && on_gate?(i) && flags.equal?(local) && !local.frozen?
        # Observe the surf receipt before transfer; leaving Route 27 clears
        # its temporary witness. Commit only after the exact native landing.
        next unless (first_west ? west_at_gate? : west_ready?(local))
        BlueRegionTravel.move_to(goal)
        next unless active? && $game_player && $game_map &&
                    [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal &&
                    flags.equal?(local) && !local.frozen?
        data = receipt(local)
        next unless data && (i == 0 || data["foyer"])
        local[KEY] = data.merge(PROGRESS[i] => true) unless data[PROGRESS[i]]
        local[WEST_KEY] = @west_identity.dup if first_west
        completed = true
      end
    ensure
      @busy = false
    end
    completed
  end

  def self.terrain(x, y)
    return nil unless scope? && $map_factory && $map_factory.respond_to?(:getTerrainTagFromCoords)
    $map_factory.getTerrainTagFromCoords($game_map.map_id, x, y, true)
  end

  def self.valid_lane?
    plain, upper, crest = terrain(*FOOT), terrain(8, 3), terrain(8, 4)
    return false unless plain && plain.can_surf_freely && upper && upper.can_surf_freely &&
                        crest && crest.waterfall_crest
    [5, 6, 7].all? { |y| tag = terrain(8, y); tag && tag.waterfall }
  end

  def self.member(candidate = nil)
    return nil unless scope? && active? && !debug? && $game_player && [$game_player.x, $game_player.y] == FOOT &&
                      $game_player.direction == 8 && !$game_player.through && !$game_player.move_route_forcing &&
                      $PokemonGlobal && $PokemonGlobal.surfing && !$PokemonGlobal.diving &&
                      !$PokemonGlobal.ascending_waterfall && !$PokemonGlobal.descending_waterfall &&
                      valid_lane? && $player && BlueJohtoLeague.waterfall_allowed?(true) &&
                      BlueJohtoDanceTheater.field_surf_ready?
    local = flags
    return nil unless west_ready?(local)
    data = receipt(local)
    ice = BlueJohtoIceDepths.receipt(BlueJohtoIceDepths.flags)
    item = BlueJohtoIceDepths.native_hm if ice && ice["hm"]
    return nil unless data && data["falls"] && item && $bag && $bag.has?(item.id)
    $player.party.find do |p|
      p && (candidate.nil? || p.equal?(candidate)) && p.respond_to?(:able?) && p.able? &&
        p.respond_to?(:hasMove?) && p.hasMove?(MOVE)
    end
  end

  def self.can_use?(pokemon, tell = false)
    return true if !@busy && pokemon && member(pokemon)
    pbMessage(_INTL("Suba a coluna de frente, com Surf, a HM do Ice Path e um Pokémon apto com Waterfall.")) if tell
    false
  end

  def self.confirm(pokemon)
    can_use?(pokemon, true) && pbConfirmMessage(_INTL("Usar Waterfall nesta coluna de Tohjo Falls?"))
  end

  def self.native_start_allowed?
    !!(@selected && member(@selected).equal?(@selected))
  end

  def self.use(pokemon)
    return false unless can_use?(pokemon) && defined?(pbHiddenMoveAnimation)
    @busy = true
    begin
      pbHiddenMoveAnimation(pokemon)
      return false unless member(pokemon).equal?(pokemon)
      local = flags
      data = receipt(local)
      return false unless data && !local.frozen?
      player, field, map = $game_player, $PokemonGlobal, $game_map
      @selected = pokemon
      # Native v21.1 starts the ascent with both the movement flag and
      # Through enabled. Keep the proof in memory until the physical end.
      pbAscendWaterfall
      return false unless $game_player.equal?(player) && $PokemonGlobal.equal?(field) &&
                          $game_map.equal?(map) && field.ascending_waterfall == true && player.through == true
      @witness = { flags: local, player: player, field: field, map: map, offset: 0 }
      true
    ensure
      @selected = nil
      @busy = false
    end
  end

  def self.step(event)
    claim = @witness
    return false unless claim && event.equal?($game_player)
    field = claim[:field]
    if !scope? || !active? || debug? || !event.equal?(claim[:player]) ||
       !$game_map.equal?(claim[:map]) || !$PokemonGlobal.equal?(field) || !flags.equal?(claim[:flags]) ||
       !field.surfing || field.diving || field.descending_waterfall || event.move_route_forcing ||
       event.x != FOOT[0] || event.direction != 8 || !valid_lane?
      @witness = nil
      return false
    end
    index = claim[:offset]
    ascending = field.ascending_waterfall == true && event.through == true
    # The engine can fire on_step_taken again for the same position when
    # the map interpreter is running. A repeat is not a new physical step.
    return false if index.positive? && event.y == TRACK[index - 1] && ascending
    finished = index == TRACK.size - 1 && !field.ascending_waterfall && !event.through
    unless event.y == TRACK[index] && (index == TRACK.size - 1 ? finished : ascending)
      @witness = nil
      return false
    end
    claim[:offset] += 1
    return true if claim[:offset] < TRACK.size
    @witness = nil
    local = claim[:flags]
    data = receipt(local)
    return false unless data && data["falls"] && west_ready?(local) && !local.frozen?
    local[KEY] = data.merge("crossed" => true) unless data["crossed"]
    true
  end
end
