module BlueUnovaSkyarrowGate
  def self.open?
    return false unless $game_map && $game_map.map_id==4044 && $game_player &&
      [$game_player.x,$game_player.y]==[20,0] && BlueUnovaPinwheelGate.open?
    marks=BlueUnovaFennelCut.regional_state.fetch("field_events").fetch("UNOVA",[])
    [BlueUnovaPinwheelSkull::HELD,BlueUnovaPinwheelSkull::GORM,BlueUnovaPinwheelSkull::RETURNED].all? { |mark| marks.include?(mark) } &&
      BlueUnovaPinwheelGrunts::STEPS.all? { |step| marks.include?(BlueUnovaPinwheelGrunts.flag(step)) } &&
      $bag && $bag.quantity(BlueUnovaPinwheelSkull::SKULL)==0
  end
end
