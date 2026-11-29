# The optional west shortcut cannot bring a fresh Violet save into Goldenrod.
module BlueJohtoVioletWest
  def self.forward(map_id, target, x, y, direction)
    return false unless defined?(BlueJohtoGoldenrod) && defined?(BlueJohtoViolet) &&
                        $game_map && $game_map.map_id == map_id
    flags = BlueJohtoGoldenrod.progress
    return false unless flags
    unless BlueJohtoViolet.badge_earned? && flags["ilex_passed"]
      pbMessage(_INTL("Esta trilha reabre depois da Insígnia Zephyr e da travessia da Floresta Ilex."))
      return false
    end
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    return false unless [target, x, y, direction].all? { |v| v.is_a?(Integer) } &&
                        target != map_id && (1..999).cover?(target) && x >= 0 && y >= 0 &&
                        [2, 4, 6, 8].include?(direction)
    pbFadeOutIn { BlueRegionTravel.move_to([target, x, y, direction]) }
    $game_map && $game_map.map_id == target
  end
end
