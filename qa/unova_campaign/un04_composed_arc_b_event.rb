module BlueUnovaUN04ArcB
  def self.last_grunt
    records=BlueUnovaFennelCut.regional_state&.fetch("field_events",{})
    flags=records && records.fetch("UNOVA",[])
    flags && flags.include?(BlueUnovaPinwheelGrunts.flag(:grunt4)) ?
      BlueUnovaPinwheelSkull.play(0) : BlueUnovaPinwheelGrunts.play(3)
  end
end
