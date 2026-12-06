module BlueUnovaNimbasaCoaster
  MAP_ID=4039
  READY="NIMBASA_FERRIS_N_DEFEATED".freeze
  MARKS={a:"NIMBASA_COASTER_A_SWITCH".freeze,b:"NIMBASA_COASTER_B_SWITCH".freeze}.freeze
  SWITCHES={a:[19,27],b:[33,22]}.freeze
  def self.state
    record=BlueUnovaFennelCut.regional_state
    return nil unless record && BlueRegions.local_achievements(record,"UNOVA").include?("INSECT")
    flags=record.fetch("field_events")
    flags if flags.fetch("UNOVA",[]).include?(READY)
  end
  def self.at?(xy)
    $game_map && $game_map.map_id==MAP_ID && $game_player && [$game_player.x,$game_player.y]==xy
  end
  def self.ride?(section)
    flags=state
    return false unless flags
    local=flags.fetch("UNOVA",[])
    case section
    when :entry then at?([10,30])
    when :a then at?([22,25]) && local.include?(MARKS[:a])
    when :b then at?([36,20]) && local.include?(MARKS[:a]) && local.include?(MARKS[:b])
    when :loop then at?([22,11]) && local.include?(MARKS[:a]) && local.include?(MARKS[:b])
    else false
    end
  end
  def self.press(section)
    return false if $DEBUG || !SWITCHES.key?(section) || !at?(SWITCHES.fetch(section))
    flags=state
    return false unless flags
    local=flags.fetch("UNOVA",[])
    return false if local.include?(MARKS.fetch(section)) || (section==:b && !local.include?(MARKS[:a]))
    flags["UNOVA"]=local+[MARKS.fetch(section)]
    true
  end
end
