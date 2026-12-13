# frozen_string_literal: true
require_relative "alola_primary_v01_ultra_ride_course"
m=BlueAlolaV01UltraRideCourse
def assert(ok,message)
  raise message unless ok
end
def steer(r,n)
  (n-r.lane).abs.times { n<r.lane ? r.left : r.right }
end
[0,1,2].each do |lane|
  ride=m::Ride.new
  m::MAX_FRAMES.times do
    break if ride.result!=:flying
    head=ride.upcoming.first
    if head && head[0]-ride.distance<=ride.speed
      target=head[1]
      target=(target+1)%3 if head[2]==:storm || (head[2]==:white && target!=lane)
      steer(ride,target)
    end
    ride.advance
  end
  assert(ride.result==:arrived && ride.lane==lane && ride.arrivals_at==6092 &&
    ride.rings.positive? && ride.hits.zero?,"each reachable white portal must choose the same city")
end
damaged=m::Ride.new
10.times do
  h=damaged.upcoming.first
  steer(damaged,h[2]==:storm ? h[1] : (h[1]+1)%3) if h && h[0]-damaged.distance<=damaged.speed
  damaged.advance
end
while damaged.distance<110
  h=damaged.upcoming.first
  steer(damaged,h[2]==:storm ? h[1] : (h[1]+1)%3) if h && h[0]-damaged.distance<=damaged.speed
  damaged.advance
end
assert(damaged.hits>0 && damaged.energy==0 && damaged.speed==1,"collisions must slow the ride")
while damaged.result==:flying
  h=damaged.upcoming.first
  steer(damaged,(h[1]+1)%3) if h && h[0]-damaged.distance<=damaged.speed
  damaged.advance
end
assert(damaged.result==:missed && damaged.arrivals_at.nil?,"missing the gates must not teleport")
interrupted=m::Ride.new
interrupted.advance
assert(interrupted.cancel==:aborted && interrupted.advance==:aborted && interrupted.arrivals_at.nil?,
  "cancelling a ride must not change story state")
puts "ALOLA_PRIMARY_V01_WARP_RIDE_COURSE_OK"
