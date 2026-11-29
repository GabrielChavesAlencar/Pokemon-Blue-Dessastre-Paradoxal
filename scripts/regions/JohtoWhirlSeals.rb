# This slice has no method that can open or enter Whirl Islands.
module BlueJohtoWhirlSeals
  SIDES = [:NW, :NE, :SW, :SE].freeze

  def self.at?(map)
    $game_map && $game_map.map_id == map && defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
  end

  def self.closed(route, side)
    return false unless route == 643 && at?(route) && SIDES.include?(side)
    pbMessage(_INTL("A boca da caverna está selada. Há correnteza forte ao redor das ilhas."))
    false
  end

  def self.deep(room)
    return false unless room == 646 && at?(room)
    pbMessage(_INTL("O caminho mais profundo permanece fechado. As escadas de volta continuam livres."))
    false
  end
end
