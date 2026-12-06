# Topological lift transfers for authored Kanto-style Driftveil Gym (4021).
module BlueUnovaDriftveilLifts
  MAP=4021
  PLATFORMS={
    entry: [9,31,17,28,18,28,7,34].freeze,
    mine: [22,24,30,22,31,22,17,28].freeze,
    beam: [36,19,28,14,27,14,30,22].freeze,
    lower: [23,12,14,8,13,8,28,14].freeze
  }.freeze
  FLAGS=BlueUnovaDriftveilClay::LIFTS
  STAGES=PLATFORMS.keys

  def self.gym_open?
    return false if $DEBUG || !$game_map || $game_map.map_id!=4019 || !$game_player ||
      [$game_player.x,$game_player.y]!=[30,7]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("BOLT") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(BlueUnovaDriftveilPlasmaClimax::RELEASED)
  end

  def self.request(stage)
    return false if $DEBUG || !$game_map || $game_map.map_id!=MAP || !$game_player
    i=STAGES.index(stage)
    return false unless i && [$game_player.x,$game_player.y]==PLATFORMS.fetch(stage)[0,2] &&
      $game_player.direction==8
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("BOLT")
    events=state.fetch("field_events")
    marks=events.fetch("UNOVA",[])
    return false unless marks.include?(BlueUnovaDriftveilPlasmaClimax::RELEASED) &&
      FLAGS.first(i).all? { |flag| marks.include?(flag) }
    # Only the native transfer page calls this. Arrival proof validates its destination.
    unless marks.include?(FLAGS.fetch(i))
      events["UNOVA"]=marks+[FLAGS.fetch(i)]
    end
    true
  end
end
