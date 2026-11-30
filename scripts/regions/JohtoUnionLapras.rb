# J19 independent optional native static encounter. No personal timezone,
# automatic schedules, map hooks, encounter tables or form policy here.
module BlueJohtoUnionLapras
  RECEIPT = "union_cave_lapras_friday_v1".freeze
  MODES = ["SPEND_ON_RETURN", "KEEP_ON_RETURN"].freeze

  def self.action(map_id, event_id, x, y, sx, sy, loss_mode, draw_mode)
    return false if @busy
    state = encounter_state(map_id, event_id, x, y, sx, sy, loss_mode, draw_mode)
    return false unless state
    @busy = true
    begin
      return false unless pbConfirmMessage(_INTL("Um Lapras se aproxima da margem. Quer enfrentá-lo?"))
      current = encounter_state(map_id, event_id, x, y, sx, sy, loss_mode, draw_mode)
      return false unless current && current[0].equal?(state[0]) && current[1].equal?(state[1]) && current[2] == state[2]
      foe = pbGenerateWildPokemon(:LAPRAS, 20)
      return false unless defined?(Pokemon) && foe.is_a?(Pokemon) && foe.species == :LAPRAS && foe.level == 20
      result = WildBattle.start_core(foe)
      return false unless result.instance_of?(Integer)
      consume = [1, 3, 4].include?(result) ||
                (result == 2 && loss_mode == "SPEND_ON_RETURN") ||
                (result == 5 && draw_mode == "SPEND_ON_RETURN")
      # Only a returned result from this exact encounter can consume its
      # native starting date. Native defeat/blackout handling stays intact.
      if consume && BlueJohtoPilot.regional_state.equal?(state[0]) &&
         state[0]["johto_pilot"].equal?(state[1])
        state[1][RECEIPT] = state[2]
      end
      consume
    ensure
      @busy = false
    end
  end

  def self.encounter_state(map_id, event_id, x, y, sx, sy, loss_mode, draw_mode)
    return nil unless [map_id, event_id, x, y, sx, sy].all? { |n| n.instance_of?(Integer) } &&
                      map_id > 0 && event_id > 0 && [x, y, sx, sy].all? { |n| n >= 0 } &&
                      (x - sx).abs + (y - sy).abs == 1 &&
                      MODES.include?(loss_mode) && MODES.include?(draw_mode) &&
                      !$DEBUG && $game_temp && !$game_temp.in_battle && !$game_temp.waiting_trainer &&
                      $game_temp.battle_rules.is_a?(Hash) && $game_temp.battle_rules.empty? &&
                      $PokemonGlobal && !$PokemonGlobal.partner && !$PokemonGlobal.surfing &&
                      defined?(BlueJohtoPilot) && defined?(BlueJohtoUnionDepths) &&
                      BlueJohtoUnionDepths.b2_arrived_from_reviewed_stairs? &&
                      $game_map && $game_map.map_id == map_id && $game_player &&
                      $game_player.respond_to?(:pbFacingEvent) && $player && $player.party.is_a?(Array) &&
                      $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? } &&
                      defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
                      respond_to?(:pbGenerateWildPokemon, true) && respond_to?(:pbGetTimeNow, true) &&
                      defined?(GameData::Species) && GameData::Species.respond_to?(:exists?) &&
                      GameData::Species.exists?(:LAPRAS)
    marker = $game_map.events[event_id]
    return nil unless marker && marker.id == event_id && marker.x == x && marker.y == y &&
                      $game_player.x == sx && $game_player.y == sy &&
                      $game_player.pbFacingEvent(true).equal?(marker)
    script = "BlueJohtoUnionLapras.action(#{map_id},#{event_id},#{x},#{y},#{sx},#{sy},\"#{loss_mode}\",\"#{draw_mode}\")"
    commands = marker.list if marker.respond_to?(:list)
    return nil unless commands.is_a?(Array) && commands.length == 2 &&
                      commands[0].code == 355 && commands[0].parameters == [script] && commands[1].code == 0
    state = BlueJohtoPilot.regional_state
    flags = state["johto_pilot"] if state
    today = pbGetTimeNow
    return nil unless flags.is_a?(Hash) && today.is_a?(Time) && today.wday == 5
    key = today.year * 10000 + today.month * 100 + today.day
    if flags.key?(RECEIPT)
      day = flags[RECEIPT]
      return nil unless day.instance_of?(Integer) && day.positive? && day != key
    end
    [state, flags, key]
  end

  private_class_method :encounter_state
end
