# frozen_string_literal: true

require "json"
require_relative "alola_starter_transaction"

def plan(**overrides)
  base = {
    :owner => "discardable-slot-a/player-a/journey-a", :edition => "ULTRA_SUN",
    :entry => :new_game, :region => :alola, :map_id => 6010,
    :event => :route_01_starter_choice, :receipt => nil, :party_size => 0,
    :capacity => 6, :choice => "ROWLET"
  }
  AlolaStarterTransaction.plan(**base.merge(overrides))
end

def equal(expected, actual)
  raise "Expected #{expected.inspect}, got #{actual.inspect}" unless expected == actual
end

AlolaStarterTransaction::EDITIONS.each do |edition|
  AlolaStarterTransaction::STARTERS.each do |species|
    status, delta = plan(:edition => edition, :choice => species, :party_size => 1)
    equal(:grant, status)
    equal(species, delta.fetch(:add_species))
    equal(true, delta.frozen?)
    equal(true, delta.fetch(:record_receipt).frozen?)
    reopened = JSON.parse(JSON.generate(delta.fetch(:record_receipt)))
    # A boxed starter no longer appears in the party, but the receipt blocks repeats.
    equal([:already_granted, nil], plan(:edition => edition, :receipt => reopened))
    equal([:invalid_receipt, nil], plan(:edition => edition, :receipt => reopened,
      :owner => "discardable-slot-b/player-b/journey-b"))
    other = (AlolaStarterTransaction::EDITIONS - [edition]).first
    equal([:invalid_receipt, nil], plan(:edition => other, :receipt => reopened))
  end
end

equal([:visitor, nil], plan(:entry => :regional_visit, :party_size => 3))
equal([:wrong_location, nil], plan(:event => :regional_agent_arrival))
equal([:wrong_location, nil], plan(:event => :region_menu))
equal([:wrong_location, nil], plan(:map_id => 6027))
equal([:wrong_campaign, nil], plan(:region => :kanto))
equal([:wrong_campaign, nil], plan(:edition => "SUN"))
equal([:cancelled, nil], plan(:choice => nil))
equal(:grant, plan(:choice => "LITTEN").first) # Cancel never consumed the choice.
equal([:invalid_choice, nil], plan(:choice => "PIKACHU"))
equal([:party_full, nil], plan(:party_size => 6))
equal([:invalid_party, nil], plan(:party_size => 7))
equal([:invalid_receipt, nil], plan(:receipt => {}))
puts "ALOLA_AL01A_R01_STARTER_POLICY_OK native=false installed=false saves_written=0"
