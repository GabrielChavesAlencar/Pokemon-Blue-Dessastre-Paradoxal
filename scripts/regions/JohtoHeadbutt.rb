# J20 independent field action, dormant unless an authored local event calls it.
# Native Essentials 21.1 pbHeadbutt retains its dialog, animation, odds and
# battle behavior. No hook, custom save fields, encounter patch or menu.
module BlueJohtoHeadbutt
  METHODS = [:HeadbuttLow, :HeadbuttHigh].freeze

  def self.action(map_id, event_id, x, y, stand_x, stand_y)
    return false if @busy
    tree = verified_tree(map_id, event_id, x, y, stand_x, stand_y)
    return false unless tree
    @busy = true
    begin
      pbHeadbutt(tree) == true
    ensure
      @busy = false
    end
  end

  def self.verified_tree(map_id, event_id, x, y, stand_x, stand_y)
    return nil unless [map_id, event_id, x, y, stand_x, stand_y].all? { |n| n.is_a?(Integer) } &&
                      map_id > 0 && event_id > 0 && x >= 0 && y >= 0 && stand_x >= 0 && stand_y >= 0 &&
                      (x - stand_x).abs + (y - stand_y).abs == 1 &&
                      !$DEBUG && defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state &&
                      $game_map && $game_map.map_id == map_id &&
                      $game_player && $game_player.respond_to?(:pbFacingEvent) &&
                      $player && $player.respond_to?(:get_pokemon_with_move) &&
                      $PokemonEncounters && $PokemonEncounters.respond_to?(:has_encounter_type?) &&
                      defined?(GameData::Move) && GameData::Move.respond_to?(:exists?) &&
                      GameData::Move.exists?(:HEADBUTT) &&
                      defined?(GameData::EncounterType) && GameData::EncounterType.respond_to?(:exists?) &&
                      respond_to?(:pbHeadbutt, true) && $stats
    tree = $game_map.events[event_id]
    return nil unless tree && tree.name == "JH_J20_TREE_#{event_id}" &&
                      tree.x == x && tree.y == y &&
                      $game_player.x == stand_x && $game_player.y == stand_y &&
                      $game_player.pbFacingEvent(true).equal?(tree)
    return nil unless METHODS.all? { |method|
      GameData::EncounterType.exists?(method) && $PokemonEncounters.has_encounter_type?(method)
    }
    # Use the same finder as stock pbHeadbutt. Do not use debug as a stand-in
    # for an actual living Pokémon that knows the move.
    mon = $player.get_pokemon_with_move(:HEADBUTT)
    return nil unless mon && mon.respond_to?(:able?) && mon.able?
    tree
  end
  private_class_method :verified_tree
end
