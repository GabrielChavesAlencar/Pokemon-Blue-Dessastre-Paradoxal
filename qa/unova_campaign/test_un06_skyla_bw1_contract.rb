require_relative "un06_skyla_bw1_contract"
m=BlueUnovaSkylaBW1
raise "wrong Skyla lineup" unless m::PARTY.map { |slot| slot[0,2] }==[[:SWOOBAT,33],[:UNFEZANT,33],[:SWANNA,35]] &&
  m::PARTY.all? { |slot| slot[2]==1 && slot[4].nil? && slot[5].uniq.size==4 }
raise "invalid group of BW1 gym trainers" unless m::TRAINERS.values.map(&:size)==[2,2,2,1,1] &&
  m::TRAINERS.values.flatten(1).all? { |s,lv,g,ability,item,moves| s.is_a?(Symbol) && [32,33].include?(lv) && g==0 &&
    ability.is_a?(Symbol) && item.nil? && moves.uniq.size==4 }
raise "wrong BW1 reward" unless m::BADGE=="JET" && m::REWARD_LABEL=="TM62" && m::REWARD_MOVE==:ACROBATICS
puts "UNOVA_UN06_SKYLA_BW1_ROSTER_SOURCE_ONLY leader_slots=3 trainer_slots=8 trainer_moves_verified=true native_tested=false"
