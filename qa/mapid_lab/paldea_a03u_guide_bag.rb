# frozen_string_literal: true
# Disposable QA for one Guide in the exact Decades Bag, no map or save code.
module PaldeaA03uGuideBag
  ITEM = :ADVENTUREGUIDE

  # This helper is not installed or linked to the desk event.
  def self.receive_once(bag)
    raise ArgumentError, "expected a native PokemonBag" unless bag.is_a?(PokemonBag)
    case bag.quantity(ITEM)
    when 1 then return :preowned
    when 0 then # only a genuinely absent copy may be added
    else return :inconsistent
    end
    return :capacity_refused unless bag.add_all(ITEM, 1)
    raise "bag reported success without storing one Guide" unless bag.quantity(ITEM) == 1
    :added
  end
end
