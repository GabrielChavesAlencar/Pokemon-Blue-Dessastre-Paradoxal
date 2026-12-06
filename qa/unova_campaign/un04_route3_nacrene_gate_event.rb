# QA-only west threshold, guarded on the Route 3 side. The return remains safe.
module BlueUnovaRoute3NacreneGate
  def self.open?
    return false unless $game_map && $game_map.map_id==4048 && $game_player &&
                        [$game_player.x,$game_player.y]==[0,17]
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    local=state.fetch("field_events").fetch("UNOVA",[])
    BlueUnovaWellspringReturn::REQUIRED.all? { |flag| local.include?(flag) } &&
      local.include?(BlueUnovaWellspringReturn::DONE)
  end
end
