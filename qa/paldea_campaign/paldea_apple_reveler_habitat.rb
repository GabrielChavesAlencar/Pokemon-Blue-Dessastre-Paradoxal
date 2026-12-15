# frozen_string_literal: true
# To be called only by the source-verified native composer after physical map,
# tileset, edition and save ownership are proven. There is no automatic binding.
module PaldeaKitakamiPrairieContract
  def self.way_home_complete?(global)
    return false unless global && defined?(PaldeaKitakamiSigns::G)
    owner = PaldeaKitakamiSigns::G
    owner.respond_to?(:base_ending?) && owner.base_ending?(global) == true
  end

  def self.provider
    -> { defined?($PokemonGlobal) && way_home_complete?($PokemonGlobal) }
  end
end
