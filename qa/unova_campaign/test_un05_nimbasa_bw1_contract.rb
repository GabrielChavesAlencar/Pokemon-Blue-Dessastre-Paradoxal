require_relative "un05_nimbasa_bw1_contract"
m=BlueUnovaNimbasaBW1
def need(value)
  raise "Nimbasa BW1 source contract failed" unless value
end
need(m::PARTIES[:daycare_plasma].map { |p| p[0,3] }==[[:WATCHOG,18,0],[:TRUBBISH,18,0]])
need(m::PARTIES[:ferris_n].map { |p| p[0,2] }==[[:SANDILE,22],[:DARUMAKA,22],[:SCRAGGY,22],[:SIGILYPH,22]])
need(m::PARTIES[:elesa].map { |p| p[0,3] }==[[:EMOLGA,25,0],[:EMOLGA,25,1],[:ZEBSTRIKA,27,0]])
need(m::PARTIES[:elesa].all? { |p| p.last.include?(:VOLTSWITCH) })
need(m::PARTIES.values.flatten(1).all? { |p| p.last.uniq.size==4 })
m::ORDER.each_with_index do |action,cursor|
  need(m.step(cursor,action,region: :UNOVA,rivals_complete:true,succeeded:true)==cursor+1)
  need(m.step(cursor+1,action,region: :UNOVA,rivals_complete:true,succeeded:true)==cursor+1)
  [[:KANTO,true,true],[:UNOVA,false,true],[:UNOVA,true,false]].each do |region,c,r|
    need(m.step(cursor,action,region:region,rivals_complete:c,succeeded:r)==cursor)
  end
  (m::ORDER-[action]).each do |other|
    need(m.step(cursor,other,region: :UNOVA,rivals_complete:true,succeeded:true)==cursor)
  end
end
need(!m.musical_available?(2) && m.musical_available?(3) && !m::ORDER.include?(:musical))
need(m::GYM_TRAINERS.values.map(&:size)==[2,1,2,1] && m::GYM_TRAINERS[:cody].first[1]==25)
need(m::GYM_TRAINERS.values.flatten(1).all? { |row| row.last.uniq.size==4 })
puts "UNOVA_UN05_NIMBASA_DAYCARE_N_ELESA_BW1_CONTRACT_SOURCE_ONLY teams=3 party_slots=9 native_tested=false"
