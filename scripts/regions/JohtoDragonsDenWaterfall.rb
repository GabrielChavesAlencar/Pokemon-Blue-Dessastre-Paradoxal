# Opt-in Waterfall lane solely in the authored Dragon's Den Lake. Keep
# native dispatcher/effect behavior for every other place and game save.
module BlueJohtoDragonsDenWaterfall
  BASE = [14, 8].freeze
  SHAFT = [7, 6, 5].freeze
  TOP = [14, 4].freeze
  LANDING = [14, 3].freeze
  SHORE = [14, 2].freeze
  EXIT = [15, 2].freeze
  BELOW = [14, 9].freeze
  RETURN = [3, 12, 8].freeze
  MOVE = :WATERFALL

  module NativeDirect
    def pbWaterfall(*args, &block)
      return super unless BlueJohtoDragonsDenWaterfall.scope?
      member = BlueJohtoDragonsDenWaterfall.member
      return false unless BlueJohtoDragonsDenWaterfall.confirm(member, true)
      BlueJohtoDragonsDenWaterfall.use(member)
    end

    def pbAscendWaterfall(*args, &block)
      return super unless BlueJohtoDragonsDenWaterfall.scope?
      return false unless BlueJohtoDragonsDenWaterfall.native_start_allowed?
      super
    end
    private :pbWaterfall, :pbAscendWaterfall
  end

  module NativeMenu
    def triggerCanUseMove(move, pokemon, show_message)
      return super unless move == :WATERFALL && BlueJohtoDragonsDenWaterfall.scope?
      BlueJohtoDragonsDenWaterfall.can_use?(pokemon, show_message)
    end

    def triggerConfirmUseMove(move, pokemon)
      return super unless move == :WATERFALL && BlueJohtoDragonsDenWaterfall.scope?
      BlueJohtoDragonsDenWaterfall.confirm(pokemon)
    end

    def triggerUseMove(move, pokemon)
      return super unless move == :WATERFALL && BlueJohtoDragonsDenWaterfall.scope?
      BlueJohtoDragonsDenWaterfall.use(pokemon)
    end
  end

  def self.register(lake)
    return false unless defined?(BlueJohtoDragonsDen) && BlueJohtoDragonsDen.lake_map?(lake) &&
                        defined?(BlueJohtoIceDepths) && defined?(HiddenMoveHandlers) &&
                        defined?(pbAscendWaterfall) && defined?(pbWaterfall) &&
                        [:triggerCanUseMove, :triggerConfirmUseMove, :triggerUseMove].all? { |m|
                          HiddenMoveHandlers.respond_to?(m)
                        } && defined?(pbRgssExists?) && pbRgssExists?(format("Data/Map%03d.rxdata", lake))
    return @lake == lake if @lake
    HiddenMoveHandlers.singleton_class.prepend(NativeMenu)
    Object.prepend(NativeDirect)
    @lake = lake
    true
  end

  def self.scope?
    !!(@lake && $game_map && $game_map.map_id == @lake && BlueJohtoBlackthorn.record)
  end

  def self.terrain(x, y)
    return nil unless $map_factory && $map_factory.respond_to?(:getTerrainTagFromCoords)
    $map_factory.getTerrainTagFromCoords(@lake, x, y, true)
  end

  # v21.1's pbAscendWaterfall turns Through on. Inspect this authored route
  # before handing control to it; terrain tags alone cannot prove safe exits.
  def self.clear_lane_with_retreat?
    map, player = $game_map, $game_player
    return false unless map.respond_to?(:valid?) && map.respond_to?(:passable?) &&
                        map.respond_to?(:events) && map.events.is_a?(Hash)
    lane = [BELOW, BASE, *SHAFT.map { |y| [BASE[0], y] }, TOP, LANDING, SHORE, EXIT]
    return false unless lane.all? { |pos| map.valid?(*pos) } &&
                        map.events.each_value.all? { |event| event.respond_to?(:at_coordinate?) }
    occupied = lane.map { |pos| map.events.values.select { |event| event.at_coordinate?(*pos) } }
    return false unless occupied[0...-1].all?(&:empty?) && occupied[-1].size == 1
    exit_event = occupied[-1][0]
    return false unless exit_event.name == "JH_J16_DRAGONS_DEN_SAFE_CREST" &&
                        [exit_event.x, exit_event.y] == EXIT && exit_event.through &&
                        exit_event.trigger == 1
    route = exit_event.list
    return false unless route.is_a?(Array) && route.size == 2 &&
                        route[0].code == 201 && route[0].parameters == [0, @lake, *RETURN, 0] &&
                        route[1].code == 0
    # Native dismount uses the shore cell; both directions of the walking
    # link to the native retreat have to remain open after dismount.
    shore_terrain, exit_terrain = terrain(*SHORE), terrain(*EXIT)
    return false unless [shore_terrain, exit_terrain].all? { |tag| tag && !tag.can_surf && !tag.ice && !tag.ledge }
    map.passable?(*SHORE, 2, player) && map.passable?(*SHORE, 6, player) &&
      map.passable?(*EXIT, 4, player)
  end

  def self.native_lane_here?
    return false unless scope? && $game_player && [$game_player.x, $game_player.y] == BASE &&
                        $game_player.direction == 8 && !$game_player.through &&
                        $PokemonGlobal && $PokemonGlobal.surfing && !$PokemonGlobal.diving &&
                        !$PokemonGlobal.ascending_waterfall && !$PokemonGlobal.descending_waterfall &&
                        !($DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL))
    base, below, crest, landing = [BASE, BELOW, TOP, LANDING].map { |pos| terrain(*pos) }
    return false unless [base, below, landing].all? { |tag| tag && tag.can_surf_freely } &&
                        crest && crest.can_surf && crest.waterfall_crest
    SHAFT.all? { |y| tag = terrain(BASE[0], y); tag && tag.waterfall && tag.can_surf } &&
      clear_lane_with_retreat?
  end

  def self.member(candidate = nil)
    return nil unless native_lane_here? && BlueJohtoDragonsDen.earned_rising? &&
                      BlueJohtoBlackthorn.waterfall_allowed?(true) && $player
    map_flags = BlueJohtoIceDepths.receipt(BlueJohtoIceDepths.flags)
    return nil unless map_flags && map_flags["hm"]
    item = BlueJohtoIceDepths.native_hm
    return nil unless item && $bag && $bag.respond_to?(:has?) && $bag.has?(item.id)
    $player.party.find do |p|
      p && (candidate.nil? || p.equal?(candidate)) && p.respond_to?(:able?) && p.able? &&
        p.respond_to?(:hasMove?) && p.hasMove?(MOVE)
    end
  end

  def self.can_use?(pokemon, show = false)
    return true if !@busy && pokemon && member(pokemon)
    pbMessage(_INTL("A cachoeira exige a Insígnia Rising, a HM obtida no Ice Path e um Pokémon apto com Waterfall.")) if show
    false
  end

  def self.confirm(pokemon, show = false)
    can_use?(pokemon, show) && pbConfirmMessage(_INTL("Usar Waterfall para subir a cachoeira?"))
  end

  def self.native_start_allowed?
    !!(@selected && member(@selected).equal?(@selected))
  end

  def self.use(pokemon)
    return false unless can_use?(pokemon) && defined?(pbHiddenMoveAnimation)
    @busy = true
    begin
      pbHiddenMoveAnimation(pokemon)
      return false unless member(pokemon).equal?(pokemon) && defined?(pbAscendWaterfall)
      @selected = pokemon
      # Native effect starts motion, collision and statistics; no substitute
      # teleport and no call if the real waterfall no longer faces the user.
      pbAscendWaterfall
      !!($PokemonGlobal && $PokemonGlobal.ascending_waterfall)
    ensure
      @selected = nil
      @busy = false
    end
  end
end
