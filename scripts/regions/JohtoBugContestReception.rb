# Read only the existing native contest state at the certified Johto desk.
# Do not use pbBugContestState: it lazily writes a new state into the save.
module BlueJohtoBugContestReception
  def self.ask(map_id, event_id, x, y, stand_x, stand_y, actor_name_hex = nil)
    return false unless actor_name_hex.is_a?(String) && actor_name_hex.match?(/\A(?:[0-9a-f]{2}){1,255}\z/) &&
                        [map_id, event_id, x, y, stand_x, stand_y].all? { |n| n.is_a?(Integer) } &&
                        map_id > 0 && event_id > 0 && [x, y, stand_x, stand_y].all? { |n| n >= 0 } &&
                        (x - stand_x).abs + (y - stand_y).abs == 1 &&
                        defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state &&
                        $game_map && $game_map.map_id == map_id &&
                        $game_player && $game_player.respond_to?(:pbFacingEvent)
    desk = $game_map.events[event_id]
    return false unless desk && desk.id == event_id && desk.respond_to?(:name) &&
                        desk.name.is_a?(String) && desk.name.unpack1("H*") == actor_name_hex &&
                        desk.x == x && desk.y == y &&
                        $game_player.x == stand_x && $game_player.y == stand_y &&
                        $game_player.pbFacingEvent(true).equal?(desk)
    case local_status(map_id)
    when :judging
      pbMessage(_INTL("A sessão vinculada a esta recepção já está na fase de avaliação."))
    when :running
      pbMessage(_INTL("Há uma sessão do concurso em andamento vinculada a esta recepção."))
    else
      pbMessage(_INTL("Não há sessão local em andamento confirmada neste balcão."))
      party = $player.party if $player && $player.respond_to?(:party)
      if party.is_a?(Array) && party.all? { |mon| mon.respond_to?(:able?) } &&
         !party.any? { |mon| mon.able? }
        pbMessage(_INTL("No momento, não há Pokémon apto na sua equipe."))
      end
    end
    pbMessage(_INTL("Esta recepção apenas orienta. Não faz inscrições nem inicia o concurso."))
    true
  end

  def self.local_status(map_id)
    return nil unless defined?(::BugContestState) && defined?($PokemonGlobal) && $PokemonGlobal &&
                      $PokemonGlobal.respond_to?(:bugContestState)
    state = $PokemonGlobal.bugContestState
    return nil unless state.instance_of?(::BugContestState) &&
                      state.respond_to?(:pbOffLimits?) && state.respond_to?(:inProgress?) &&
                      state.respond_to?(:decided?) && state.pbOffLimits?(map_id) == false &&
                      state.inProgress? == true
    return :judging if state.decided? == true
    return :running if state.decided? == false
    nil
  end
  private_class_method :local_status
end
