# Detached QA fixture. Never require this file from an installed plugin.
# Compose the real Journey module between an attempt owner and a synthetic
# Battle constructor. The lower receiver sees only Journey's effective args.
module KalosK11JourneyWitnessFixture
  class Refused < StandardError; end
  private_constant :Refused

  def self.run(source)
    state = BlueKalosFlareLegendary
    expected = state.species_here
    return :blocked unless expected && source && source.species.to_s == expected
    origin = context
    ticket = nil
    effective = nil
    entered = false
    receiver = Class.new
    receiver.define_method(:initialize) do |scene, allies, foes, trainers, opponents|
      raise Refused unless scene.nil? && allies.equal?(origin[2].party) &&
                           trainers.equal?(origin[2]) && opponents.nil? &&
                           origin.zip(KalosK11JourneyWitnessFixture.context).all? { |a, b| a.equal?(b) } &&
                           !ticket && foes.is_a?(Array) && foes.size == 1
      candidate = foes.fetch(0)
      raise Refused unless candidate && candidate.class == source.class &&
                           candidate.species.to_s == expected
      ticket = state.begin_attempt(candidate)
      raise Refused unless ticket && state.authorize_native(ticket)
      effective = candidate
    end
    receiver.prepend(BlueJourney::WildTeams)
    receiver.new(nil, origin[2].party, [source], origin[2], nil)
    # The engine is represented by a fixture callback; the state receives no
    # arbitrary clone chosen by the callback, only what Journey actually sent.
    entered = true
    result = yield effective
    state.finish_attempt(ticket, result)
  rescue Refused
    :blocked
  ensure
    if ticket
      # An exception after battle entry cannot implicitly leave a retry path.
      # In a real adapter the native scope must be able to distinguish an
      # aborted battle from a failed store; until then a throw is review only.
      state.mark_for_review(ticket) if entered && $!
      state.abort(ticket)
    end
  end

  def self.context
    [$game_map, $game_player, $player, $PokemonGlobal, $PokemonStorage,
     BlueKalosFlareLegendary.container_for($PokemonStorage)]
  end
end
