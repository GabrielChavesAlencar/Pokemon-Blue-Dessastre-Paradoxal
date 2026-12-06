require_relative "un06_chargestone_bw1_contract"
m=BlueUnovaChargestoneBW1
raise "wrong early BW1 scene order" unless m::ENTRY_ORDER==%i[triad_and_n_warning juniper_lucky_egg first_crystal] &&
  m::GIFT==:LUCKYEGG && m::FINISH_ORDER==%i[plasma_sublevel_clear n_exit_battle mistralton_departure]
raise "wrong Chargestone exit party" unless m::PARTY.map(&:first)==%i[BOLDORE FERROSEED JOLTIK KLINK] &&
  m::PARTY.all? { |row| row[1]==28 && row[4].nil? && row.last.uniq.size==4 } && m::PARTY.last[2]==2
need=m::ENTRY_ORDER+[:plasma_sublevel_clear]
raise "N available before the lower story" if m.late_battle_ready?(m::ENTRY_ORDER) || m.late_battle_ready?([:plasma_sublevel_clear])
raise "N could not or could repeatedly battle" unless m.late_battle_ready?(need) && !m.late_battle_ready?(need+[:n_exit_battle])
puts "UNOVA_UN06_CHARGESTONE_BW1_STORY_AND_N_SOURCE_ONLY early_stages=3 exit_trainer_slots=4 native_tested=false"
