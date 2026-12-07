# frozen_string_literal: true

# AL01a: branch-isolated policy for the native R01 adapter, not a map event.
# All inputs must come from the owning game session, never from a dialogue menu.
module AlolaStarterTransaction
  STARTERS = %w[ROWLET LITTEN POPPLIO].freeze
  EDITIONS = %w[ULTRA_SUN ULTRA_MOON].freeze
  ROUTE_01_REFERENCE = 6010
  RECEIPT_KEY = "alola_usum_r01_starter_v1"
  CHOICE_EVENT = :route_01_starter_choice

  # Receipt and party append are a single proposed transition. The game adapter
  # must commit both or neither; this policy never creates a Pokémon or writes a save.
  def self.plan(owner:, edition:, entry:, region:, map_id:, event:, receipt:, party_size:, capacity:, choice:)
    return [:wrong_campaign, nil] unless EDITIONS.include?(edition) && region == :alola &&
      owner.is_a?(String) && !owner.empty?
    return [:visitor, nil] unless entry == :new_game
    return [:wrong_location, nil] unless map_id == ROUTE_01_REFERENCE && event == CHOICE_EVENT
    return [:invalid_party, nil] unless party_size.is_a?(Integer) && capacity.is_a?(Integer) &&
      capacity.positive? && party_size.between?(0, capacity)
    unless receipt.nil?
      return [valid_receipt?(receipt, owner, edition) ? :already_granted : :invalid_receipt, nil]
    end
    return [:cancelled, nil] if choice.nil?
    return [:invalid_choice, nil] unless STARTERS.include?(choice)
    return [:party_full, nil] if party_size == capacity

    payload = {
      "key" => RECEIPT_KEY, "owner" => owner.dup.freeze,
      "edition" => edition.dup.freeze, "species" => choice.dup.freeze
    }.freeze
    [:grant, { :add_species => payload.fetch("species"), :record_receipt => payload }.freeze]
  end

  def self.valid_receipt?(receipt, owner, edition)
    receipt.is_a?(Hash) && receipt.size == 4 && receipt["key"] == RECEIPT_KEY &&
      receipt["owner"] == owner && receipt["edition"] == edition && STARTERS.include?(receipt["species"])
  end
  private_class_method :valid_receipt?
end
