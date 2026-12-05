# Blue-authored replacement for the Route 2 Pokédex aide.
module BlueKantoPilot
  def self.route2_flash
    return false unless kanto_current? && $game_map && $game_map.map_id == kanto_map_id(21) && $player && $bag
    flags = (progress["pilot_items"] ||= [])
    eligible_key = "KANTO_021_FLASH_AIDE"
    granted_key = "KANTO_021_FLASH_AIDE_REAL_HM"
    # HM05 in the shared Decades base is Waterfall. Only metadata-proven
    # Flash machines count; never consume or exchange a Waterfall item.
    ids = BlueRegionalPolicy::KANTO_HM_ITEMS.fetch(:FLASH).select { |id| BlueRegionalPolicy.flash_hm?(id) }
    return false if ids.empty?
    pc = $PokemonGlobal.respond_to?(:pcItemStorage) ? $PokemonGlobal.pcItemStorage : nil
    owned = ids.any? { |id| $bag.has?(id) } ||
      (pc && pc.respond_to?(:items) && pc.items.any? { |item| item.is_a?(Array) && ids.include?(item[0]) && item[1].to_i > 0 })
    unless owned || flags.include?(granted_key)
      # The earlier one-time Waterfall grant already proved Pokédex
      # eligibility. Correct it once, even if the old item was stored.
      if !flags.include?(eligible_key) && $player.pokedex.owned_count(0) < 10
        pbMessage(t("Register 10 different Pokémon as caught in the Kanto Pokédex, then come back for Flash.",
          "Registre 10 espécies diferentes como capturadas na Pokédex de Kanto e volte para receber Flash."))
        return false
      end
      return false unless pbReceiveItem(ids.first)
    end
    flags << eligible_key unless flags.include?(eligible_key)
    flags << granted_key unless flags.include?(granted_key)
    pbMessage(t("Kanto's Thunder Badge lets you use Flash outside battle.",
      "A Insígnia do Trovão de Kanto permite usar Flash fora da batalha."))
    true
  end
end
