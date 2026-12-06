require_relative "un05_route5_bw1_contract"
m=BlueUnovaRoute5BW1
choices=%i[SNIVY TEPIG OSHAWOTT]
raise "wrong Route 5 starter response" unless choices.map { |s| m.rival(s).map(&:first) }==
  [%i[LIEPARD PANSAGE TRANQUILL PIGNITE],%i[LIEPARD PANSEAR TRANQUILL DEWOTT],%i[LIEPARD PANPOUR TRANQUILL SERVINE]]
choices.each do |s|
  row=m.rival(s)
  raise "wrong level/item combination" unless row.map { |r| r[1] }==[24,24,24,26] &&
    row.first[4].nil? && row[2][4].nil? && row.last[4]==:SITRUSBERRY && row.all? { |r| r.last.uniq.size==4 }
end
raise "opposing partner battle teams changed" unless m::OPPONENTS.values.map { |r| r[0,3] }==[[:HERDIER,26,1],[:HERDIER,26,0]] &&
  m::OPPONENTS.values.all? { |r| r[4]==:SITRUSBERRY }
puts "UNOVA_UN05_ROUTE5_CHEREN_PRESCHOOLERS_BW1_SOURCE_ONLY rival_variants=3 partner_foes=2 native_tested=false"
