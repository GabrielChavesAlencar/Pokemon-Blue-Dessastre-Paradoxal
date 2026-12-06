require_relative "un05_driftveil_bw1_contract"
m=BlueUnovaDriftveilBW1
def need(value)
  raise "Driftveil BW1 source contract failed" unless value
end
need(m::PARTY.map { |p| p[0,3] }==[[:KROKOROK,29,0],[:PALPITOAD,29,0],[:EXCADRILL,31,0]])
need(m::PARTY.all? { |p| p.last.size==4 && p.last.include?(:BULLDOZE) })
m::ORDER.each_with_index do |action,cursor|
  need(m.step(cursor,action,region: :UNOVA,bolt:true,succeeded:true)==cursor+1)
  need(m.step(cursor+1,action,region: :UNOVA,bolt:true,succeeded:true)==cursor+1)
  [[:KANTO,true,true],[:UNOVA,false,true],[:UNOVA,true,false]].each do |region,has_badge,result|
    need(m.step(cursor,action,region:region,bolt:has_badge,succeeded:result)==cursor)
  end
  (m::ORDER-[action]).each do |wrong|
    need(m.step(cursor,wrong,region: :UNOVA,bolt:true,succeeded:true)==cursor)
  end
end
need(!m.bridge_open?(3) && m.bridge_open?(4))
need(!m.gym_open?(6) && m.gym_open?(7))
need(!m.quake?(8) && m.quake?(9))
need(!m.bulldoze_ready?(9) && m.bulldoze_ready?(10))
puts "UNOVA_UN05_DRIFTVEIL_CLAY_BW1_CONTRACT_SOURCE_ONLY team_slots=3 delayed_tm=true native_tested=false"
