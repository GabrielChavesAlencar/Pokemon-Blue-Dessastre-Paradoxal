require_relative "un06_route7_cheren_brycen_bw1_contract"
m=BlueUnovaRoute7CherenBW1
teams=%i[SNIVY TEPIG OSHAWOTT].map { |start| m.party(start) }
raise "wrong Route 7 starter response" unless teams.map { |row| row.map(&:first) }==[
  %i[UNFEZANT LIEPARD SIMISAGE PIGNITE],%i[UNFEZANT LIEPARD SIMISEAR DEWOTT],%i[UNFEZANT LIEPARD SIMIPOUR SERVINE]]
raise "wrong held items/levels" unless teams.all? { |party| party.map { |p| p[1] }==[33,33,33,35] &&
  party.all? { |slot| slot[2]==0 && slot[4] && slot[5].uniq.size==4 } }
raise "wrong HM" unless m::SURF_MOVE==:SURF && m::HM_LABEL=="HM03"
b=BlueUnovaBrycenBW1
raise "wrong BW1 Icirrus badge, TM or party" unless b::BADGE=="FREEZE" && b::TM_LABEL=="TM79" &&
  b::MOVE==:FROSTBREATH && b::PARTY.map { |p| p[0,3] }==[[:VANILLISH,37,0],[:CRYOGONAL,37,2],[:BEARTIC,39,0]] &&
  b::PARTY.all? { |slot| slot[4].nil? && slot[5].uniq.size==4 }
raise "wrong six Icirrus BW1 teams" unless b::TRAINERS.values.map(&:size)==[3,1,1,2,2,2] &&
  b::TRAINERS.values.flatten(1).all? { |species,level,gender,ability,item,moves| species.is_a?(Symbol) &&
    [35,36,37].include?(level) && [0,1,2].include?(gender) && ability.is_a?(Symbol) && item.nil? && moves.uniq.size==4 }
puts "UNOVA_UN06_ROUTE7_CHEREN_SURF_BRYCEN_SOURCE_ONLY rival_sets=3 brycen_slots=3 gym_trainer_slots=11 badge=FREEZE native_tested=false"
