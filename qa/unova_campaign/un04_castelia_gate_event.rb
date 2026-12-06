module BlueUnovaCasteliaGate
  def self.open?
    return false unless $game_map && $game_map.map_id==4065 && $game_player &&
      [$game_player.x,$game_player.y]==[51,9] && BlueUnovaPinwheelGate.open?
    events=BlueUnovaFennelCut.regional_state.fetch("field_events").fetch("UNOVA",[])
    events.include?("PINWHEEL_DRAGON_SKULL_RETURNED") && $bag && $bag.quantity(:UNOVA_QA_DRAGON_SKULL)==0
  end
end
