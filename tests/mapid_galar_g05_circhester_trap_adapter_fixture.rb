require "json"
require_relative "../scripts/regions/GalarCirchesterTrapCourse"
require_relative "../scripts/regions/GalarLateGymStory"
def ck(x,what);raise what unless x;end
package=JSON.parse(File.read(ARGV.fetch(0))).fetch("rooms")
mod=BlueGalarCirchesterTrapCourse
player_class=Struct.new(:id)
def path(begin_cell,destination,floor,forbidden)
  dirs=BlueGalarCirchesterTrapCourse::OFFSETS
  q=[begin_cell]
  visits={begin_cell=>nil}
  q.each do |p|
    break if p==destination
    dirs.each do |dir,(dx,dy)|
      n=[p[0]+dx,p[1]+dy]
      next if visits.key?(n)||!floor.include?(n)||(forbidden.include?(n)&&n!=destination)
      visits[n]=[p,dir]
      q << n
    end
  end
  raise "fixture cannot reach chosen coordinate" unless visits.key?(destination)
  reverse=[]
  p=destination
  while (pre=visits[p])
    reverse << [p,pre[1]]
    p=pre[0]
  end
  reverse.reverse
end

[:sword,:shield].each do |edition|
  s=package.fetch("19-circhester-estadio-missao-#{edition}-v1")
  checked_floor=s.fetch("safe_cells")
  pits=s.fetch("pit_art_candidates")
  ck(pits.sort==mod::PITS.sort&&checked_floor.size>400,"exact staged footprint is incomplete")
  possible=pits.select do |px,py|
    mod::OFFSETS.values.any?{|dx,dy| checked_floor.include?([px+dx,py+dy])}
  end
  hosted_floor=checked_floor+possible
  $PokemonGlobal=Object.new
  $player=player_class.new(88)
  who=[$PokemonGlobal,$player,88,0].freeze
  ready=true
  frame=1
  at=mod::START
  launches=0
  falls=[]
  token=Object.new
  wrong=proc{true}
  ck(mod.prepare(edition:edition,art:"wrong",owner:wrong,armed:wrong,verify:wrong,floor:wrong,reset:wrong,complete:wrong).nil?,"accepted wrong image")
  story=BlueGalarLateGymStory.bind(owner:proc{who},edition:edition,opal_badge:proc{true},
    marnie_win:proc{false},witness:proc{|kind,gym,m,_|kind==:mission&&gym==:circhester&&m[:proof][:token].equal?(token)})
  c=mod.prepare(edition:edition,art:s.fetch("art_sha256"),owner:proc{who},armed:proc{ready},
    floor:proc{|p|hosted_floor.include?(p)},verify:proc{|_,m,_|m[:token].equal?(token)&&m[:at]==at},
    reset:proc{|from,to,_|falls<<[from,to];at=to;{from:from,at:to,owner:88,starter:0,frame:frame,token:token}},
    complete:proc{|receipt|launches+=1;story.observe(:mission,:circhester,receipt)})
  mark=proc{{at:at,owner:88,starter:0,frame:frame,token:token}}
  ck(c&&!c.enter!(mark.call.merge(owner:99))&&!c.enter!(mark.call.merge(token:Object.new))&&c.enter!(mark.call),"unsafe mission entry")
  ck(!c.finish!(mark.call)&&c.detector(mark.call)==:none,"finished before the three courses")
  ck(c.step!(mark.call.merge(from:at,direction:8))==:blocked,"turn without movement")
  move=proc do |dst, forbidden|
    route=path(at,dst,hosted_floor,forbidden)
    values=route.map do |pos,direction|
      from=at; at=pos; frame+=1
      c.step!(mark.call.merge(from:from,direction:direction))
    end
    ck(values.none?{|v|[:blocked,:restart_required].include?(v)},"missed authenticated movement")
    values.last
  end
  # Bottom pit has a dry approach, resets to start, and grants no section.
  move.call([18,35],pits)
  ck(c.detector(mark.call)==:near,"detector did not report a nearby signed pit")
  approach=[18,34]
  ck(move.call(approach,pits-[approach])==:fell&&at==mod::START&&falls.size==1,"first pit did not reset safely")
  ck(!c.finish!(mark.call),"pit skip")
  # Taking the side of an actual bridge, not stepping on a hidden single tile,
  # must qualify. Falling still uses the safe center for the reset.
  move.call([8,27],pits)
  # This middle-field pit resets to the last completed gate rather than
  # granting the second section early or clearing the first.
  middle=[18,23]
  ck(move.call(middle,pits-[middle])==:fell&&at==mod::CHECKS[0]&&falls.size==2,"middle pit did not use first checkpoint")
  ck(!c.finish!(mark.call),"middle pit granted a pass")
  safe=[17,35]
  if checked_floor.include?(safe)
    # Negative owner/lock checks at an exact registered position.
    ready=false; ck(c.detector(mark.call).nil?,"detector after inactivation"); ready=true
  end
  move.call([25,16],pits)
  ck(move.call(mod::CHECKS[2],pits)==:ready&&c.finish!(mark.call)&&launches==1,"failed full course")
  ck(!c.finish!(mark.call)&&launches==1,"duplicate course completion")
  wrong_player=$player
  at=mod::START; frame+=1
  ck(c.enter!(mark.call),"cannot enter second staged visit")
  $player=player_class.new(88)
  ck(c.detector(mark.call).nil?&&!c.finish!(mark.call),"same ID on different player passed")
  $player=wrong_player; c.leave!
end
puts "MAPID_GALAR_G05_CIRCHESTER_TRAPS_SOURCE_OK editions=2 sections=3 checkpoint_falls=4 native=false"
