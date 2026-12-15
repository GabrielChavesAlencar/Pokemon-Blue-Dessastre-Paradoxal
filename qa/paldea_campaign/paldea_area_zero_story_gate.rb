# Story contract only. No map, runtime event or saved progress is written here.
module PaldeaAreaZeroStoryGate
  H=PaldeaTreasureHunt
  A=H::A
  ARCS={
    victory_road:"paldea.story.victory.nemona_final.v1",
    path_of_legends:"paldea.story.legends.arven_final.v1",
    starfall_street:"paldea.story.starfall.penny_final.v1",
  }.freeze
  STATIONS=(1..4).map { |n| "paldea.story.area_zero.station_#{n}.v1".freeze }.freeze
  AI_CLEARED="paldea.story.area_zero.professor_won.v1".freeze
  PROTOCOL_CLEARED="paldea.story.area_zero.protocol_won.v1".freeze
  TEAM={
    Scarlet:{professor: :SADA,guardian: :KORAIDON}.freeze,
    Violet:{professor: :TURO,guardian: :MIRAIDON}.freeze,
  }.freeze

  def self.available?(global)
    H.briefed?(global) && ARCS.values.all? { |k| A.current_state(global)[k]==true }
  end

  def self.station_allowed?(global,n)
    return false unless available?(global) && n.is_a?(Integer) && n.between?(1,4)
    state=A.current_state(global)
    STATIONS.first(n-1).all? { |key| state[key]==true }
  end

  def self.lab_allowed?(global)
    available?(global) && STATIONS.all? { |k| A.current_state(global)[k]==true }
  end

  def self.guardian_allowed?(global,edition)
    expected=TEAM[edition]
    !!(expected && lab_allowed?(global) &&
       A.current_state(global)[AI_CLEARED]==expected[:professor])
  end

  def self.credits_allowed?(global,edition)
    guardian_allowed?(global,edition) &&
      A.current_state(global)[PROTOCOL_CLEARED]==TEAM.fetch(edition)[:guardian]
  end
end
