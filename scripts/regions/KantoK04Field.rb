# Blue-authored replacement for the Route 2 Pokédex aide.
module BlueKantoPilot
  ROUTE2_FLASH_IDS = [:HM05, :HMFLASH, :BLUE_KANTO_HM_FLASH].freeze

  def self.route2_flash_item_ids
    ROUTE2_FLASH_IDS.select do |id|
      item = GameData::Item.try_get(id)
      item && item.id == id && item.is_HM? && item.move == :FLASH
    end
  end

  def self.route2_flash
    return false unless kanto_current? && $game_map && $game_map.map_id == kanto_map_id(21) && $player && $bag
    flags = (progress["pilot_items"] ||= [])
    key = "KANTO_021_FLASH_AIDE"
    ids = route2_flash_item_ids
    return false if ids.empty?
    pc = $PokemonGlobal.respond_to?(:pcItemStorage) ? $PokemonGlobal.pcItemStorage : nil
    owned = ids.any? { |id| $bag.has?(id) } ||
      (pc && pc.respond_to?(:items) && pc.items.any? { |item| item.is_a?(Array) && ids.include?(item[0]) && item[1].to_i > 0 })
    if owned
      pbMessage(t("The Boulder Badge lets you use Flash outside battle in Kanto.",
        "A Insígnia da Rocha permite usar Flash fora da batalha em Kanto."))
      return true
    end
    # A previous reward record may refer to Waterfall on the Decades item table.
    # Restore the intended tool on interaction; never remove or re-label Waterfall.
    if !flags.include?(key) && $player.pokedex.owned_count(0) < 10
      pbMessage(t("Register 10 different Pokémon as caught in the Kanto Pokédex, then come back for Flash.",
        "Registre 10 espécies diferentes como capturadas na Pokédex de Kanto e volte para receber Flash."))
      return false
    end
    return false unless pbReceiveItem(ids.first) && $bag.has?(ids.first)
    flags << key unless flags.include?(key)
    true
  end
end
