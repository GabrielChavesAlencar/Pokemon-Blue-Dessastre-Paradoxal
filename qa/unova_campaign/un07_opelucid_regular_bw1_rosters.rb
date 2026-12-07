# White/BW1 common gym trainer tables, not city houses or Black 2/White 2.
module BlueUnovaOpelucidRegularBW1
  AXE3=%i[FALSESWIPE DRAGONCLAW DRAGONDANCE].freeze
  AXE4=[*AXE3,:TAUNT].freeze
  DEINO3=%i[CRUNCH SLAM DRAGONPULSE].freeze
  DRED=%i[DRAGONCLAW CHIPAWAY REVENGE NIGHTSLASH].freeze
  TRAINERS={
    webster:[[:FRAXURE,41,0,:RIVALRY,nil,AXE4]],
    olwen:[[:DEINO,41,1,:HUSTLE,nil,[*DEINO3,:WORKUP]]],
    jose:[[:FRAXURE,40,0,:RIVALRY,nil,AXE3],[:FRAXURE,40,0,:RIVALRY,nil,AXE4]],
    clara:[[:FRAXURE,41,1,:MOLDBREAKER,nil,AXE4]],
    hugo:[[:DRUDDIGON,42,0,:ROUGHSKIN,nil,DRED]],
    tom:[[:DEINO,39,0,:HUSTLE,nil,DEINO3],[:FRAXURE,39,0,:RIVALRY,nil,AXE3],
         [:DRUDDIGON,39,0,:ROUGHSKIN,nil,%i[CRUNCH DRAGONCLAW CHIPAWAY REVENGE]]],
    dara:[[:DEINO,40,1,:HUSTLE,nil,DEINO3],[:DRUDDIGON,40,1,:ROUGHSKIN,nil,DRED]],
    kim:[[:FRAXURE,40,1,:RIVALRY,nil,AXE3],[:FRAXURE,41,1,:RIVALRY,nil,AXE4]]
  }.transform_values { |party| party.map { |row| [*row.first(5),row.last.freeze].freeze }.freeze }.freeze
  VETERANS=%i[hugo kim].freeze
end

if ENV["BLUE_QA_UN07_OP_REGULAR"]=="1"
  require "json"
  require_relative "un07_iris_bw1_roster"
  tables=BlueUnovaOpelucidRegularBW1
  expected=BlueUnovaIrisBW1::TRAINER_SPECIES_LEVELS
  raise "BW1 trainer identities diverged" unless tables::TRAINERS.transform_values { |v| v.map { |r| r.first(3) } }==expected
  raise "invented moves or held items" unless tables::TRAINERS.values.flatten(1).all? { |row| [3,4].include?(row[5].size)&&row[4].nil? }
  puts "UNOVA_UN07_OPELUCID_EIGHT_REGULAR_WHITE_BW1_ROSTERS_SOURCE_ONLY "+JSON.generate({
    regular_rosters:tables::TRAINERS,regular_veterans:tables::VETERANS,
    engine_tested:false,legends_awarded:false,maps_mounted:0,published:false})
end
