# Private BW1 entry on the existing Nuvema -> Rota 1 door.
module BlueUnovaRoute1Entry
  LINE="Mãe: Pegue o Mapa da Cidade antes de seguir pela Rota 1.".freeze

  def self.bw1_started?
    state=BlueUnovaBiancaScene.progress
    state && state[BlueUnovaStarterGift::DONE]==true &&
      BlueUnovaStarterGift::OPTIONS.map(&:to_s).include?(state[BlueUnovaStarterGift::SPECIES_KEY])
  end

  def self.allowed?
    return false unless $game_map && $game_map.map_id==4002
    return true if BlueUnovaOpeningStory.checked_in?
    return false unless bw1_started? && $player && $player.has_pokedex && $bag
    state=BlueUnovaBiancaScene.progress
    state[BlueUnovaJuniperLab::DONE]==true && state[BlueUnovaTownMap::DONE]==true &&
      $bag.has?(BlueUnovaTownMap::ITEM)
  end

  def self.block
    return BlueUnovaOpeningStory.block_route unless bw1_started?
    pbMessage(LINE)
  end
end
