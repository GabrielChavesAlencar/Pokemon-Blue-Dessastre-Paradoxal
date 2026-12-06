# QA-only east/west seam. Does not change G01 or register a destination.
module BlueUnovaRoute3WestGate
  CITY=4066
  ROUTE=4048
  CITY_WEST=[0,14].freeze
  ROUTE_EAST=[39,14].freeze

  def self.at?(id,cell,facing)
    $game_map && $game_map.map_id==id && $game_player &&
      [$game_player.x,$game_player.y]==cell && $game_player.direction==facing
  end
  def self.may_enter?
    return false unless at?(CITY,CITY_WEST,4)
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    local=state.fetch("field_events").fetch("UNOVA",[])
    return local.include?(BlueUnovaFennelFollowup::RESCUED) &&
           local.include?(BlueUnovaFennelFollowup::GEAR_DELIVERED)
  end
  def self.may_return?
    !!at?(ROUTE,ROUTE_EAST,6)
  end
end
