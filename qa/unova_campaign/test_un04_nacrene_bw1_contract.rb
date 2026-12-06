require_relative "un04_nacrene_bw1_contract"
m=BlueUnovaNacreneContract
def need(value)
  raise "nacrene source contract failed" unless value
end
need(m::PARTIES[:n].map { |row| row[0,2] } == [[:PIDOVE,13],[:TYMPOLE,13],[:TIMBURR,13]])
need(m::PARTIES[:lenora].map { |row| row[0,2] } == [[:HERDIER,18],[:WATCHOG,20]])
need(m::PARTIES.values.flatten(1).all? { |row| row[3].size==4 })
need(m::BOOKS.values.uniq.size==5 && m::REWARDS=={badge:"BASIC",machine: :TM67, move: :RETALIATE})
m::CONTROLS.each_with_index do |action,cursor|
  action_options=m::CONTROLS-[action]
  action_options.each { |wrong| need(m.step(cursor,wrong,region: :UNOVA,completed: true,wellspring_return: true)==cursor) }
  [
    [:KANTO,true,true],[:UNOVA,false,true],[:UNOVA,true,false],[:UNOVA,2,true]
  ].each { |region,done,ret| need(m.step(cursor,action,region:region,completed:done,wellspring_return:ret)==cursor) }
  need(m.lenora_access?(cursor)==(action==:lenora_win))
  need(m.step(cursor,action,region: :UNOVA,completed: true,wellspring_return: true)==cursor+1)
  need(m.step(cursor+1,action,region: :UNOVA,completed: true,wellspring_return: true)==cursor+1)
end
need(m::LIBRARY_TRAINERS.values.map(&:size)==[1,1,3])
need(m::LIBRARY_TRAINERS[:carter_win].first==[:PATRAT,17,0,:RUNAWAY,%i[BIDE DETECT SANDATTACK CRUNCH]])
need(m::LIBRARY_TRAINERS[:satomi_win].first==[:HERDIER,17,1,:INTIMIDATE,%i[TACKLE BITE LEER TAKEDOWN]])
need(m::LIBRARY_TRAINERS[:lydia_win].all? { |row| row==[:LILLIPUP,15,1,:VITALSPIRIT,%i[TACKLE BITE LEER TAKEDOWN]] })
puts "UNOVA_UN04_NACRENE_N_LENORA_LIBRARY_BW1_CONTRACT_SOURCE_ONLY books=5 ordered_checks=13 no_native_changes=true"
