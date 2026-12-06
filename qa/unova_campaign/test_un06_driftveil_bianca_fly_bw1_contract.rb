require_relative "un06_driftveil_bianca_fly_bw1_contract"
m=BlueUnovaDriftveilBiancaBW1
expected=[%i[HERDIER PANPOUR MUSHARNA SERVINE],%i[HERDIER PANSAGE MUSHARNA PIGNITE],%i[HERDIER PANSEAR MUSHARNA DEWOTT]]
sets=%i[SNIVY TEPIG OSHAWOTT].map { |choice| m.party(choice) }
raise "bad Driftveil Bianca matchup" unless sets.map { |team| team.map(&:first) }==expected
raise "changed rows" unless sets.all? { |team| team.map { |row| row[1] }==[26,26,26,28] &&
  team.all? { |row| row[2]==1 && row[4].nil? && row[5].uniq.size==4 } }
raise "wrong HM identity" unless m::MOVE==:FLY && m::LABEL=="HM02"
puts "UNOVA_UN06_DRIFTVEIL_BIANCA_FLY_BW1_SOURCE_ONLY variants=3 after_clay=true before_route6=true native_tested=false awarded=false"
