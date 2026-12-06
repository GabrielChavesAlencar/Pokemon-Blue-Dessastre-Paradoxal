require_relative "un05_route4_rivals_bw1_contract"
m=BlueUnovaRoute4Rivals
def need(value)
  raise "Route 4 rival source contract failed" unless value
end
choices=%i[SNIVY TEPIG OSHAWOTT]
need(choices.map { |s| m.party(:bianca,s).map(&:first) } ==
    [%i[HERDIER PANSEAR MUNNA DEWOTT],%i[HERDIER PANPOUR MUNNA SERVINE],%i[HERDIER PANSAGE MUNNA PIGNITE]])
need(choices.map { |s| m.party(:cheren,s).map(&:first) } ==
    [%i[PIDOVE LIEPARD PANSAGE PIGNITE],%i[PIDOVE LIEPARD PANSEAR DEWOTT],%i[PIDOVE LIEPARD PANPOUR SERVINE]])
choices.each do |s|
  bianca=m.party(:bianca,s)
  cheren=m.party(:cheren,s)
  need(bianca.map { |p| p[1..2] }==[[18,1],[18,1],[18,1],[20,1]] && bianca.all? { |p| p[4].nil? })
  need(cheren.map { |p| p[1..2] }==[[20,0],[20,0],[20,0],[22,0]] && cheren.map { |p| p[4] }==[nil,nil,nil,:SITRUSBERRY])
  need((bianca+cheren).all? { |p| p[5].uniq.size==4 })
end
m::ORDER.each_with_index do |action,cursor|
  need(m.step(cursor,action,region: :UNOVA,insect: true,succeeded: true)==cursor+1)
  need(m.step(cursor+1,action,region: :UNOVA,insect: true,succeeded: true)==cursor+1)
  [[:KANTO,true,true],[:UNOVA,false,true],[:UNOVA,true,false]].each do |region,badge,result|
    need(m.step(cursor,action,region:region,insect:badge,succeeded:result)==cursor)
  end
  (m::ORDER-[action]).each do |other|
    need(m.step(cursor,other,region: :UNOVA,insect:true,succeeded:true)==cursor)
  end
end
puts "UNOVA_UN05_ROUTE4_RIVALS_BW1_CONTRACT_SOURCE_ONLY teams=6 party_slots=24 no_native_changes=true"
