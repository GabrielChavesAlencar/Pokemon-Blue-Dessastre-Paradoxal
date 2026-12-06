require_relative "un04_route3_wellspring_contract"
c = BlueUnovaWellspringContract
def need(value)
  raise "Wellspring contract assertion failed" unless value
end
chosen = %i[SNIVY TEPIG OSHAWOTT]
need(chosen.map { |s| c.cheren(s).first.first } == %i[TEPIG OSHAWOTT SNIVY])
chosen.each do |s|
  foe, cat = c.cheren(s)
  need(foe[1,2] == [14, :ORANBERRY] && foe.last.uniq.size == 4)
  need(cat == [:PURRLOIN, 12, nil, %i[GROWL ASSIST SANDATTACK FURYSWIPES]])
end
expected = [:PATRAT, 12, nil, %i[LEER BITE BIDE DETECT]]
need(c.opponents(:plasma_single) == [expected])
need(c.opponents(:plasma_partner_double) == [expected, expected])

valid = %i[cheren plasma_single plasma_partner_double return_to_child]
state = :cheren_pending
valid.each_with_index do |action, i|
  (valid - [action]).each do |wrong|
    need(c.step(state, wrong, region: :UNOVA, succeeded: true) == state)
  end
  need(c.step(state, action, region: :KANTO, succeeded: true) == state)
  [false, nil, 2].each { |v| need(c.step(state, action, region: :UNOVA, succeeded: v) == state) }
  state = c.step(state, action, region: :UNOVA, succeeded: true)
  need(state == %i[plasma_single_pending plasma_double_pending return_pending clear][i])
  need(c.step(state, action, region: :UNOVA, succeeded: true) == state)
end
need(state == :clear)
puts "UNOVA_UN04_CHEREN_WELLSPRING_BW1_CONTRACT_SOURCE_ONLY teams=3 single=1 partner_opponents=2 no_native_changes=true"
