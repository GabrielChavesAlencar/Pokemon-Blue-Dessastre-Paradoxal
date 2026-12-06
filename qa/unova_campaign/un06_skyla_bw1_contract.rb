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
  TRAINERS={
    cliff:[[:TRANQUILL,32,0,nil],[:TRANQUILL,32,0,nil]],
    brady:[[:DUCKLETT,32,0,nil],[:WOOBAT,32,0,nil]],
    ted:[[:DUCKLETT,32,0,nil],[:SIGILYPH,32,0,nil]],
    chase:[[:UNFEZANT,33,0,nil]],
    arnold:[[:SWOOBAT,33,0,nil]]
  }.transform_values { |team| team.map(&:freeze).freeze }.freeze
end
