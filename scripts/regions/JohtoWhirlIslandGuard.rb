# Four inward guards only. No HM delivery, field effect, badge, exit or Lugia changes.
module BlueJohtoWhirlIslandGuard
  ROUTE = 643
  FIRST = 644
  SIDES = [:NE, :NW, :SE, :SW].freeze
  HM = [:HM06, :HMWHIRLPOOL].freeze

  def self.native_item(hm)
    return nil unless HM.include?(hm) && defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(hm)
    return nil unless item && item.respond_to?(:is_HM?) && item.is_HM? &&
                      item.respond_to?(:move) && item.move == :WHIRLPOOL
    item
  end

  def self.native_handler?
    defined?(HiddenMoveHandlers) && HiddenMoveHandlers.respond_to?(:hasHandler) &&
      HiddenMoveHandlers.hasHandler(:WHIRLPOOL)
  end

  def self.transfer_tuple?(tuple, map)
    tuple.is_a?(Array) && tuple.size == 4 && tuple[0] == map &&
      tuple[1].is_a?(Integer) && tuple[2].is_a?(Integer) &&
      tuple[1] >= 0 && tuple[2] >= 0 && [2, 4, 6, 8].include?(tuple[3])
  end

  def self.register(hm, mouths)
    hm = hm.to_sym if hm.is_a?(String) && ["HM06", "HMWHIRLPOOL"].include?(hm)
    return false unless native_item(hm) && native_handler? && defined?(BlueJohtoCoastalReturn) &&
                        BlueJohtoCoastalReturn.configured? && defined?(pbRgssExists?) &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    return false unless [ROUTE, FIRST, 645, 646, 647].all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) }
    return false unless mouths.is_a?(Hash) && mouths.size == SIDES.length
    points = {}
    ids = []
    mouths.each do |name, row|
      side = name.is_a?(String) && ["NE", "NW", "SE", "SW"].include?(name) ? name.to_sym : name
      return false unless SIDES.include?(side) && !points.key?(side) && row.is_a?(Array) && row.size == 5
      gate, effect, target, escape, exit_from = row
      return false unless [gate, effect].all? { |id| id.is_a?(Integer) && id.positive? } &&
                          transfer_tuple?(target, FIRST) && transfer_tuple?(escape, ROUTE) &&
                          exit_from.is_a?(Array) && exit_from.size == 2 &&
                          exit_from.all? { |pos| pos.is_a?(Integer) && pos >= 0 }
      ids.concat([gate, effect])
      points[side] = [gate, effect, target.dup.freeze, escape.dup.freeze, exit_from.dup.freeze].freeze
    end
    return false unless ids.uniq.length == ids.length &&
                        points.values.map { |row| row[2][1, 2] }.uniq.size == SIDES.size &&
                        points.values.map { |row| row[3][1, 2] }.uniq.size == SIDES.size &&
                        points.values.map { |row| row[4] }.uniq.size == SIDES.size
    registered = [hm, points.freeze].freeze
    return @binding == registered if @binding
    @binding = registered
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_whirl_safe_exit,
                      proc { |scene, changed| confirm_coastal_exit(scene, changed) })
    true
  end

  def self.sealed_message
    pbMessage(_INTL("A boca das ilhas continua selada."))
    false
  end

  def self.eligible?
    return false unless @binding && native_handler? && defined?(BlueJohtoPilot) && defined?(BlueRegions)
    state = BlueJohtoPilot.regional_state
    flags = BlueJohtoPilot.progress if state
    return false unless flags.is_a?(Hash) && flags["rocket_hq_cleared"] == true &&
                        flags["rocket_hq_whirlpool_received"] == true &&
                        BlueJohtoCoastalReturn.route41_native_arrival? &&
                        BlueRegions.local_achievements(state, "JOHTO").include?("GLACIER")
    hm = @binding[0]
    return false unless native_item(hm) && $bag && $bag.respond_to?(:has?) && $bag.has?(hm)
    return false unless BlueRegions.field_access(state, "JOHTO", "WHIRLPOOL", true) == :allowed
    return false unless $player && $player.respond_to?(:party)
    $player.party.any? do |member|
      member && member.respond_to?(:able?) && member.able? &&
        member.respond_to?(:hasMove?) && member.hasMove?(:WHIRLPOOL)
    end
  end

  def self.physical_clearance?(side, gate, proof)
    return false unless $game_map && $game_map.map_id == ROUTE && $game_player && $game_self_switches
    return false unless $game_self_switches[[ROUTE, proof, "A"]] == true
    gate_event, effect = $game_map.events[gate], $game_map.events[proof]
    return false unless gate_event && gate_event.respond_to?(:name) &&
                        gate_event.name == "JH_J13_WHIRL_#{side}_SEALED" &&
                        effect && effect.respond_to?(:name) && effect.name == "JH_J14_WHIRLPOOL_EFFECT_#{side}" &&
                        effect.respond_to?(:through) && effect.through
    # The player must actually be at the approved mouth; an arbitrary
    # direct script cannot enter the islands from elsewhere on the route.
    offsets = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}
    delta = offsets[$game_player.direction]
    delta && [$game_player.x + delta[0], $game_player.y + delta[1]] == [gate_event.x, gate_event.y]
  end

  # Only during this one reviewed transfer is the old coastal observer
  # deferred. It must not clear a checkpoint on inward or failed transfers.
  def self.defer_coast_cleanup?(old)
    old == ROUTE && !!@pending
  end

  def self.safe_pending_arrival?
    return false unless @pending && $game_map && $game_player
    target = @pending
    $game_map.map_id == target[0] && [$game_player.x, $game_player.y] == target[1, 2]
  end

  # MapFactory emits on_enter_map during Scene_Map#transfer_player, before
  # moveto and turn happen. Pair the old trigger and native requested target
  # at that point; confirm the actual landing only after spriteset creation.
  def self.note_coastal_exit(old_map, current)
    @exit_candidate = nil
    return unless @binding && !@pending && old_map == FIRST && current == ROUTE &&
                  $game_player && $game_temp
    from = [$game_player.x, $game_player.y]
    requested = [$game_temp.player_new_map_id, $game_temp.player_new_x,
                 $game_temp.player_new_y, $game_temp.player_new_direction]
    row = @binding[1].values.find { |entry| entry[4] == from && entry[3] == requested }
    @exit_candidate = row[3] if row
  end

  def self.confirm_coastal_exit(scene, changed)
    return false unless @exit_candidate
    target, @exit_candidate = @exit_candidate, nil
    return false unless changed && defined?(Scene_Map) && scene.is_a?(Scene_Map) &&
                        $game_map && $game_map.map_id == ROUTE && $game_player
    actual = [ROUTE, $game_player.x, $game_player.y, $game_player.direction]
    return false unless actual == target
    @confirmed_exit = target
    begin
      BlueJohtoCoastalReturn.clear_whirl_checkpoint_after_safe_exit
    ensure
      @confirmed_exit = nil
    end
  end

  def self.verified_exit_in_progress?
    @confirmed_exit && $game_map && $game_map.map_id == ROUTE && $game_player &&
      @confirmed_exit == [ROUTE, $game_player.x, $game_player.y, $game_player.direction]
  end

  def self.enter(route, side, gate)
    return false unless route == ROUTE && $game_map && $game_map.map_id == ROUTE && !@pending
    return sealed_message unless @binding && SIDES.include?(side)
    bound_gate, proof, target = @binding[1].fetch(side)
    return false unless bound_gate == gate
    unless eligible?
      pbMessage(_INTL("Você precisa chegar pela costa, concluir o HQ Rocket, obter a Glacier de Johto e ter Whirlpool ativo."))
      return false
    end
    unless physical_clearance?(side, gate, proof)
      pbMessage(_INTL("Use Whirlpool no redemoinho desta boca antes de entrar."))
      return false
    end
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    @pending = target
    begin
      pbFadeOutIn { BlueRegionTravel.move_to(target.dup) }
      safe_pending_arrival?
    ensure
      @pending = nil
    end
  end
end
