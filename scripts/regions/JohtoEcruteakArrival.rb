# Ecruteak arrival uses the authored Route 36 receipt, not older pilot markers.
module BlueJohtoEcruteakArrival
  LOCATORS = [:DOWSINGMACHINE, :ITEMFINDER].freeze

  def self.context(map_id)
    return nil unless defined?(BlueJohtoEcruteak) && $game_map && $game_map.map_id == map_id
    flags = BlueJohtoEcruteak.progress
    flags if flags && flags["ilex_passed"] == true
  end

  def self.forward(source, target, x, y, direction)
    flags = context(source)
    return false unless flags
    unless BlueJohtoEcruteak.earned?("PLAIN") &&
           flags["goldenrod_squirtbottle_received"] == true &&
           defined?(BlueJohtoRoute36) && BlueJohtoRoute36.clearance_received?(flags)
      pbMessage(_INTL("O acesso a Ecruteak depende da passagem de Sudowoodo ao sul."))
      return false
    end
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    return false unless [target, x, y, direction].all? { |v| v.is_a?(Integer) } &&
                        source != target && (1..999).cover?(target) && x >= 0 && y >= 0 &&
                        [2, 4, 6, 8].include?(direction)
    pbFadeOutIn { BlueRegionTravel.move_to([target, x, y, direction]) }
    return false unless $game_map && $game_map.map_id == target
    # Preserve the legacy quest keys, but only set them after the authored
    # southern-gate proof and physical Route37→Ecruteak transfer.
    flags["route36_opened"] = true
    flags["route37_visited"] = true
    BlueJohtoEcruteak.ecruteak_arrive unless flags["ecruteak_visited"]
    true
  end

  def self.guide(map_id)
    flags = context(map_id)
    return false unless flags && flags["ecruteak_visited"] && $bag && $bag.respond_to?(:has?)
    if flags["ecruteak_dowsing_received"]
      pbMessage(_INTL("Guia: O localizador ajuda a encontrar itens nas trilhas que você percorre."))
      return false
    end
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    items = LOCATORS.select do |key|
      entry = GameData::Item.try_get(key)
      entry && entry.respond_to?(:is_key_item?) && entry.is_key_item?
    end
    if items.empty?
      pbMessage(_INTL("Guia: Os localizadores ainda não chegaram. Volte mais tarde."))
      return false
    end
    unless items.any? { |id| $bag.has?(id) } ||
           (pbReceiveItem(items.first) == true && $bag.has?(items.first))
      pbMessage(_INTL("Guia: Libere espaço na Bolsa e volte para buscar o localizador."))
      return false
    end
    flags["ecruteak_dowsing_received"] = true
    pbMessage(_INTL("Guia: Use o localizador pela Bolsa para procurar itens escondidos."))
    true
  end
end
