require_relative "../scripts/regions/GalarStowSlideCourses"
m=BlueGalarStowSlideCourses
def c(ok)
  raise "Stow authored movement fixture did not preserve course boundaries" unless ok
end
[:sword,:shield].each do |edition|
  who=Object.new
  trusted=Object.new
  verify=lambda{|_,_,row|row[:token].equal?(trusted)}
  move=lambda{|a,b,_,r|{from:a,at:b,owner:r[:owner],token:trusted}}
  client=m.build(edition:edition,art:m::BOARD[edition],verify:verify,move:move)
  c(client)
  (1..3).each do |course|
    q=m.cells(course)
    info={at:q.first,owner:who,token:trusted}
    c(!client.start(course,info.merge(at:q.last)))
    c(client.start(course,info))
    c(!client.finish(info))
    q.each_cons(2) do |a,b|
      dir=m::STEP.fetch([b[0]-a[0],b[1]-a[1]])
      c(!client.steer(0,info.merge(at:a)))
      c(client.steer(dir,info.merge(at:a)))
    end
    who_else=Object.new
    trainer=m::TRAINERS[edition][course-1]
    ready=info.merge(at:q.last,trainer:trainer)
    c(!client.finish(ready.merge(owner:who_else)))
    c(!client.finish(ready.merge(trainer: :wrong)))
    c(client.finish(ready))
  end
end
puts "MAPID_GALAR_G04_STOW_THREE_COURSES_SOURCE_OK native=false installer=false"
