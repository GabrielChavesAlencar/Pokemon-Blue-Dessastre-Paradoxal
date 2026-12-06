require_relative "un04_castelia_bw1_contract"
m=BlueUnovaCasteliaContract
def need(value)
  raise "Castelia contract assertion failed" unless value
end
need(m::RAID.map { |mon| mon.first(2) } == [[:SANDILE,17],[:SANDILE,17]])
need(m::BURGH.map { |mon| mon.first(2) } == [[:WHIRLIPEDE,21],[:DWEBBLE,21],[:LEAVANNY,23]])
need(m::RAID.all? { |mon| mon.last.length==4 } && m::BURGH.all? { |mon| mon.last.length==4 })
need(m::REWARDS[:iris]!=m::REWARDS[:hideout_floor] && m::REWARDS[:burgh_move]==:STRUGGLEBUG)
m::PATH.each_with_index do |action,cursor|
  need(!m.gym_access?(cursor))
  (m::PATH-[action]).each { |wrong| need(m.story_step(cursor,wrong,region: :UNOVA,restitution:true,succeeded:true)==cursor) }
  [[:KANTO,true,true],[:UNOVA,false,true],[:UNOVA,true,false]].each do |region,prereq,result|
    need(m.story_step(cursor,action,region:region,restitution:prereq,succeeded:result)==cursor)
  end
  need(m.story_step(cursor,action,region: :UNOVA,restitution:true,succeeded:true)==cursor+1)
  need(m.story_step(cursor+1,action,region: :UNOVA,restitution:true,succeeded:true)==cursor+1)
end
cursor=m::PATH.size
need(m.gym_access?(cursor))
need(m.press(0,0,:left,cursor:0,region: :UNOVA)==0)
need(m.press(0,0,:left,cursor:cursor,region: :KANTO)==0)
bits=0
6.times do |index|
  bits=m.press(bits,index,:left,cursor:cursor,region: :UNOVA)
  need(m.gates_open(bits)==(0...index).to_a)
  need(m.press(bits,index,:left,cursor:cursor,region: :UNOVA)==bits)
  bits=m.press(bits,index,:right,cursor:cursor,region: :UNOVA)
  need(m.gates_open(bits)==(0..index).to_a)
end
need(m.gates_open(Marshal.load(Marshal.dump(bits)))==(0...6).to_a)
need(m::HARLEQUINS.keys==%i[jack kerry rick louis])
need(m::HARLEQUINS.values.map(&:size)==[2,2,1,2])
need(m::HARLEQUINS[:rick].first[0,2]==[:SEWADDLE,21])
need(m::HARLEQUINS.values.flatten(1).all? { |mon| mon.last.uniq.size==4 })
puts "UNOVA_UN04_CASTELIA_STORY_BURGH_BW1_CONTRACT_SOURCE_ONLY gates=6 posts=12 no_native_changes=true"
