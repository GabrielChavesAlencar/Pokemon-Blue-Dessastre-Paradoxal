# Android copy-only adapter for the authored West Three threshold (8020/e2).
# This module does not register a map, run a transfer, or write a story flag.
module PaldeaAreaZeroApproach
  WEST = 8020
  GATE = 8050
  EVENT = 2
  LABEL = "Paldea: West Three to Zero Gate [QA]".freeze
  THRESHOLD = [45, 43].freeze
  RECEIPTS = %w[
    paldea.story.victory.nemona_final.v1
    paldea.story.legends.arven_final.v1
    paldea.story.starfall.penny_final.v1
  ].freeze

  def self.ready_to_bind?(admit:, approved_copy:)
    return false unless approved_copy.equal?(true) && !@admit &&
      admit.respond_to?(:call) && defined?(PaldeaAndroidPrivateCampaign) &&
      defined?(PaldeaAreaZeroStoryGate) &&
      PaldeaAreaZeroStoryGate::ARCS.values == RECEIPTS &&
      PaldeaAreaZeroStoryGate.respond_to?(:available?)
    return false unless [WEST, GATE].all? { |mid|
      PaldeaIntegrated.approved?(mid) && admit.call(mid).equal?(true)
    }
    true
  end

  def self.bind!(admit:, approval:, approved_copy:)
    return false unless admit.respond_to?(:call) && ready_to_bind?(admit:approval,approved_copy:approved_copy)
    @admit = admit
    true
  end

  def self.threshold?(id, event, x, y)
    map = $game_map
    hero = $game_player
    world = $PokemonGlobal
    return false unless @admit && map && hero && world && event &&
      map.map_id == WEST && id == EVENT && [x, y] == THRESHOLD &&
      map.events[id].equal?(event) && event.name == LABEL &&
      [event.x, event.y] == THRESHOLD && (hero.x - x).abs + (hero.y - y).abs <= 1
    return false unless [WEST, GATE].all? { |mid|
      PaldeaIntegrated.approved?(mid) && @admit.call(mid).equal?(true)
    }
    return true if PaldeaAreaZeroStoryGate.available?(world)
    pbMessage("A Área Zero ainda está fechada. Termine os três caminhos da Caça ao Tesouro.")
    false
  end
end
