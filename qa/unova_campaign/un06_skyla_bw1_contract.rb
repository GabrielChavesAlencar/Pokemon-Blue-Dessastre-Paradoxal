# BW1 Mistralton Gym, never the B2W2 fan-gym roster.
module BlueUnovaSkylaBW1
  BADGE="JET".freeze
  REWARD_MOVE=:ACROBATICS
  REWARD_LABEL="TM62".freeze
  PARTY=[
    [:SWOOBAT,33,1,:UNAWARE,nil,%i[AMNESIA HEARTSTAMP ACROBATICS ASSURANCE].freeze].freeze,
    [:UNFEZANT,33,1,:BIGPECKS,nil,%i[QUICKATTACK RAZORWIND AIRSLASH LEER].freeze].freeze,
    [:SWANNA,35,1,:KEENEYE,nil,%i[AQUARING AERIALACE AIRSLASH BUBBLEBEAM].freeze].freeze
  ].freeze
  BIRD=%i[ROOST DETECT TAUNT AIRSLASH].freeze
  DUCK=%i[FEATHERDANCE AQUARING AIRSLASH ROOST].freeze
  BAT=%i[ATTRACT AMNESIA CALMMIND AIRSLASH].freeze
  TRAINERS={
    cliff:[[:TRANQUILL,32,0,:BIGPECKS,nil,BIRD],[:TRANQUILL,32,0,:BIGPECKS,nil,BIRD]],
    brady:[[:DUCKLETT,32,0,:KEENEYE,nil,DUCK],[:WOOBAT,32,0,:UNAWARE,nil,BAT]],
    ted:[[:DUCKLETT,32,0,:KEENEYE,nil,DUCK],[:SIGILYPH,32,0,:WONDERSKIN,nil,%i[AIRCUTTER LIGHTSCREEN REFLECT SYNCHRONOISE]]],
    chase:[[:UNFEZANT,33,0,:BIGPECKS,nil,BIRD]],
    arnold:[[:SWOOBAT,33,0,:UNAWARE,nil,BAT]]
  }.transform_values { |team| team.map { |row| row[5].freeze; row.freeze }.freeze }.freeze
end
