require_relative "un04_pinwheel_bw1_contract"
m=BlueUnovaPinwheelContract
raise "four encounter identities changed" unless m::PARTIES.values.map { |party| party.map { |mon| mon[0,2] } } ==
  [[[:SANDILE,16]],[[:PURRLOIN,16]],[[:PATRAT,16]],[[:PATRAT,14],[:PATRAT,14],[:SANDILE,14]]]
raise "bad Pinwheel moves" unless m::PARTIES.values.flatten(1).all? { |mon| mon.last.uniq.length==4 }
m::STEPS.each_with_index do |action,cursor|
  raise "bridge opened early" if m.bridge_access?(cursor)
  raise "inner gate out of order" unless m.inner_access?(cursor)==(cursor>1)
  (m::STEPS-[action]).each do |wrong|
    raise "skipped step" unless m.advance(cursor,wrong,regional_badge:true,region: :UNOVA,succeeded:true)==cursor
  end
  [[:KANTO,true,true],[:UNOVA,false,true],[:UNOVA,true,false]].each do |region,badge,ok|
    raise "invalid result advanced" unless m.advance(cursor,action,regional_badge:badge,region:region,succeeded:ok)==cursor
  end
  raise "step did not advance" unless m.advance(cursor,action,regional_badge:true,region: :UNOVA,succeeded:true)==cursor+1
  raise "action replayed" unless m.advance(cursor+1,action,regional_badge:true,region: :UNOVA,succeeded:true)==cursor+1
end
raise "safe exit unavailable after restitution" unless m.bridge_access?(m::STEPS.size)
puts "UNOVA_UN04_PINWHEEL_FOUR_PLASMA_BW1_CONTRACT_SOURCE_ONLY battles=4 monsters=6 no_native_changes=true"
