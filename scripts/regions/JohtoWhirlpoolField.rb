# Native hidden-move dispatch, scoped to these four opt-in Route 41 obstacles.
# Neither this module's load, nor resolving an obstacle, teleports the player.
module BlueJohtoWhirlpoolField
  ROUTE = 643
  SIDES = [:NE, :NW, :SE, :SW].freeze
  ITEMS = [:HM06, :HMWHIRLPOOL].freeze
  OFFSETS = {2 => [0, 1].freeze, 4 => [-1, 0].freeze, 6 => [1, 0].freeze, 8 => [0, -1].freeze}.freeze
  PREFIX = "JH_J14_WHIRLPOOL_EFFECT_".freeze

  module NativeDispatcher
    def hasHandler(move)
      return true if move == :WHIRLPOOL && BlueJohtoWhirlpoolField.scope?
      super
    end

    def eachHandler
      return super unless BlueJohtoWhirlpoolField.scope?
      return enum_for(:eachHandler) unless block_given?
      yielded = false
      super do |move|
        yielded = true if move == :WHIRLPOOL
        yield move
      end
      yield :WHIRLPOOL unless yielded
    end

    def triggerCanUseMove(move, pokemon, show_message)
      if move == :WHIRLPOOL && BlueJohtoWhirlpoolField.scope?
        return BlueJohtoWhirlpoolField.can_use?(pokemon, show_message)
      end
      super
    end

    def triggerConfirmUseMove(move, pokemon)
      if move == :WHIRLPOOL && BlueJohtoWhirlpoolField.scope?
        return BlueJohtoWhirlpoolField.confirm(pokemon)
      end
      super
    end

    def triggerUseMove(move, pokemon)
      if move == :WHIRLPOOL && BlueJohtoWhirlpoolField.scope?
        return BlueJohtoWhirlpoolField.use(pokemon)
      end
      super
    end
  end

  def self.hm_record(hm)
    return nil unless ITEMS.include?(hm) && defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(hm)
    return nil unless item && item.respond_to?(:is_HM?) && item.is_HM? &&
                      item.respond_to?(:move) && item.move == :WHIRLPOOL
    item
  end

  def self.point?(point)
    point.is_a?(Array) && point.size == 2 && point.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.register(hm, rooms)
    hm = hm.to_sym if hm.is_a?(String) && ["HM06", "HMWHIRLPOOL"].include?(hm)
    return false unless hm_record(hm) && defined?(HiddenMoveHandlers) && defined?(BlueJohtoPryce) &&
                        defined?(BlueJohtoCoastalReturn) && BlueJohtoCoastalReturn.configured? &&
                        defined?(pbRgssExists?) && pbRgssExists?(format("Data/Map%03d.rxdata", ROUTE))
    native = [:hasHandler, :eachHandler, :triggerCanUseMove, :triggerConfirmUseMove, :triggerUseMove]
    return false unless native.all? { |method| HiddenMoveHandlers.respond_to?(method) }
    return false unless rooms.is_a?(Hash) && rooms.size == SIDES.size
    parsed = {}
    occupancy = []
    rooms.each do |name, row|
      side = name.is_a?(String) && ["NE", "NW", "SE", "SW"].include?(name) ? name.to_sym : name
      return false unless SIDES.include?(side) && !parsed.key?(side) && row.is_a?(Array) && row.size == 5
      id, stone, approach, opposite, facing = row
      return false unless id.is_a?(Integer) && id.positive? && [stone, approach, opposite].all? { |p| point?(p) }
      return false unless OFFSETS.key?(facing)
      dx, dy = OFFSETS[facing]
      return false unless approach == [stone[0] - dx, stone[1] - dy] &&
                          opposite == [stone[0] + dx, stone[1] + dy]
      occupancy += [stone, approach, opposite]
      parsed[side] = [id, stone.dup.freeze, approach.dup.freeze, opposite.dup.freeze, facing].freeze
    end
    return false unless occupancy.uniq == occupancy && parsed.values.map(&:first).uniq.size == SIDES.size
    proposal = [hm, parsed.freeze].freeze
    return @binding == proposal if @binding
    HiddenMoveHandlers.singleton_class.prepend(NativeDispatcher)
    @binding = proposal
    true
  end

  def self.configured?
    !!(@binding && defined?(HiddenMoveHandlers) && HiddenMoveHandlers.singleton_class.ancestors.include?(NativeDispatcher))
  end

  def self.configured_for?(hm)
    configured? && @binding[0] == hm
  end

  def self.scope?
    configured? && $game_map && $game_map.map_id == ROUTE &&
      defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
  end

  def self.authorized?(pokemon = nil)
    return nil unless scope? && defined?(BlueRegions) && BlueJohtoPryce.hq_done? &&
                      BlueJohtoPryce.earned?("GLACIER") && BlueJohtoCoastalReturn.route41_native_arrival?
    state, flags = BlueJohtoPilot.regional_state, BlueJohtoPilot.progress
    return nil unless flags.is_a?(Hash) && flags["rocket_hq_whirlpool_received"] == true &&
                      BlueRegions.field_access(state, "JOHTO", "WHIRLPOOL", true) == :allowed &&
                      $bag && $bag.respond_to?(:has?) && $bag.has?(@binding[0]) && hm_record(@binding[0])
    return nil unless $PokemonGlobal && $PokemonGlobal.respond_to?(:surfing) && $PokemonGlobal.surfing &&
                      $player && $player.respond_to?(:party)
    $player.party.find do |member|
      member && (!pokemon || member.equal?(pokemon)) && member.respond_to?(:able?) && member.able? &&
        member.respond_to?(:hasMove?) && member.hasMove?(:WHIRLPOOL)
    end
  end

  def self.closed_here
    return nil unless scope? && $game_player && $game_self_switches
    position = [$game_player.x, $game_player.y]
    binding = @binding[1].find { |_side, row| row[2] == position && row[4] == $game_player.direction }
    return nil unless binding
    side, row = binding
    id, stone = row
    native = $game_map.events[id]
    return nil unless native && native.respond_to?(:name) && native.name == PREFIX + side.to_s &&
                      [native.x, native.y] == stone && native.respond_to?(:through) && !native.through &&
                      $game_self_switches[[ROUTE, id, "A"]] != true
    [side, native, id]
  end

  def self.can_use?(pokemon, show_message = false)
    return true if !@busy && authorized?(pokemon) && closed_here
    pbMessage(_INTL("Whirlpool só funciona aqui diante de um redemoinho ainda fechado, com a autorização de Johto.")) if show_message
    false
  end

  def self.confirm(pokemon)
    can_use?(pokemon) && pbConfirmMessage(_INTL("Usar Whirlpool neste redemoinho?"))
  end

  def self.use(pokemon)
    return false if @busy || !defined?(pbHiddenMoveAnimation)
    member = authorized?(pokemon)
    found = closed_here
    return false unless member && found
    side, native, id = found
    @busy = true
    begin
      # Stock render path for an actual party move. The irreversible part
      # only runs after the player and the same closed event are rechecked.
      pbHiddenMoveAnimation(member)
      now = closed_here
      return false unless authorized?(member) && now && now[0] == side && now[1].equal?(native) && now[2] == id
      key = [ROUTE, id, "A"]
      old = $game_self_switches[key]
      committed = false
      begin
        return false unless native.respond_to?(:refresh)
        $game_self_switches[key] = true
        native.refresh
        return false unless $game_self_switches[key] == true && native.through
        committed = true
      ensure
        unless committed
          $game_self_switches[key] = old
          native.refresh if native.respond_to?(:refresh)
        end
      end
    ensure
      @busy = false
    end
    pbMessage(_INTL("O redemoinho se desfez. A água está aberta para atravessar a nado."))
    true
  end

  def self.interact(map, side, event)
    return false unless map == ROUTE && SIDES.include?(side) && scope?
    current = closed_here
    if !current || current[0] != side || current[2] != event
      pbMessage(_INTL("Aproxime-se deste redemoinho pelo lado da água livre."))
      return false
    end
    member = authorized?
    return false unless HiddenMoveHandlers.triggerCanUseMove(:WHIRLPOOL, member, true) &&
                        HiddenMoveHandlers.triggerConfirmUseMove(:WHIRLPOOL, member)
    HiddenMoveHandlers.triggerUseMove(:WHIRLPOOL, member)
  end
end
