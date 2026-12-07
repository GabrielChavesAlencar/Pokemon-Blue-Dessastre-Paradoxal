# White/BW1 leader only. Party rows record gameplay facts; no trainer, map or reward is installed.
module BlueUnovaIrisBW1
  PARTY=[
    [:FRAXURE,41,1,:RIVALRY,nil,[:DRAGONTAIL,:DRAGONDANCE,:ASSURANCE,:DRAGONRAGE]],
    [:DRUDDIGON,41,1,:SHEERFORCE,nil,[:DRAGONTAIL,:REVENGE,:NIGHTSLASH,:CHIPAWAY]],
    [:HAXORUS,43,1,:MOLDBREAKER,nil,[:DRAGONTAIL,:DRAGONDANCE,:SLASH,:ASSURANCE]]
  ].map { |r| [*r.first(5),r.last.freeze].freeze }.freeze
  # Roster only, not fallback moves/abilities. Confirm those before mounting regular trainers.
  TRAINER_SPECIES_LEVELS={
    webster:[[:FRAXURE,41,0]],olwen:[[:DEINO,41,1]],
    jose:[[:FRAXURE,40,0],[:FRAXURE,40,0]],clara:[[:FRAXURE,41,1]],
    hugo:[[:DRUDDIGON,42,0]],tom:[[:DEINO,39,0],[:FRAXURE,39,0],[:DRUDDIGON,39,0]],
    dara:[[:DEINO,40,1],[:DRUDDIGON,40,1]],kim:[[:FRAXURE,40,1],[:FRAXURE,41,1]]
  }.transform_values { |rows| rows.map(&:freeze).freeze }.freeze
  LEGEND="LEGEND".freeze
  BW1_REWARD=:DRAGONTAIL
end

if ENV["BLUE_QA_UN07_IRIS_INVENTORY"]=="1"
  require "json"
  iris=BlueUnovaIrisBW1
  raise "Iris version roster changed" unless iris::PARTY.map { |r| r[0,4] }==[
    [:FRAXURE,41,1,:RIVALRY],[:DRUDDIGON,41,1,:SHEERFORCE],[:HAXORUS,43,1,:MOLDBREAKER]]
  raise "Iris held items or moves missing" unless iris::PARTY.all? { |r| r[4].nil? && r.last.size==4 }
  raise "wrong eight regular rosters" unless iris::TRAINER_SPECIES_LEVELS.size==8 && iris::TRAINER_SPECIES_LEVELS.values.sum(&:length)==13
  puts "UNOVA_UN07_WHITE_IRIS_LEADER_ROSTER_SOURCE_ONLY "+JSON.generate({
    version:"WHITE_1",leader:"Iris",leader_party:iris::PARTY,regular_species_level_rows:13,
    regular_move_sets_confirmed:false,legend_badge:iris::LEGEND,move_reward:iris::BW1_REWARD,
    engine_tested:false,party_mounted:false,published:false})
end
