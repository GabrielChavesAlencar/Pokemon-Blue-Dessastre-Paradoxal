# Only dispatches the two separately tested events at the same Wellspring location.
module BlueUnovaUN04ArcA
  def self.plasma
    state=BlueUnovaFennelCut.regional_state
    return false unless state
    local=state.fetch("field_events").fetch("UNOVA",[])
    local.include?(BlueUnovaWellspringPlasmaSolo::DONE) ?
      BlueUnovaWellspringPlasmaPartner.play : BlueUnovaWellspringPlasmaSolo.play
  end
end
