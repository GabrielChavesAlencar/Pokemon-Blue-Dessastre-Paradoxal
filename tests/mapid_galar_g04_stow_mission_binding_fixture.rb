require_relative "../scripts/regions/GalarFourthBadgeMural"
require_relative "../scripts/regions/GalarStowSlideCourses"
require_relative "../scripts/regions/GalarStowMissionBinding"
C=BlueGalarStowSlideCourses
def ck(x);raise "Stow mission/cast sequence failed" unless x;end
[:sword,:shield].each do |edition|
  $PokemonGlobal=Object.new
  $player=Struct.new(:id).new(8)
  story=BlueGalarFourthBadgeMural.build(meta:$PokemonGlobal,player:$player,owner:8,starter:9,edition:edition,
    verify:->(_,p,_){p[:signed]==true})
  course=C.build(edition:edition,art:C::BOARD.fetch(edition),verify:->(_,_,p){p[:signed]==true&&p[:owner]==8},
    move:->(a,b,d,p){p.merge(from:a,at:b)})
  gate=false
  binding=BlueGalarStowMissionBinding.prepare(story:story,course:course,
    arrived:->(p){p[:signed]==true&&p[:from_route6]==true},
    verify_victory:->(_,p){p[:result]==1&&p[:true_native]==true},armed:->{gate})
  open={owner:8,signed:true,from_route6:true}
  ck(!binding.begin!(open));gate=true
  ck(!binding.begin!(open.merge(from_route6:false))&&binding.begin!(open))
  walk=->(k){
    cells=C.cells(k)
    ck(binding.start!(k,{owner:8,signed:true,at:cells.first}))
    ck(!binding.steer(8,{owner:10,signed:true,at:cells.first}))
    cells.each_cons(2){|a,b|ck(binding.steer(C::STEP.fetch([b[0]-a[0],b[1]-a[1]]),{owner:8,signed:true,at:a}))}
    {owner:8,signed:true,at:cells.last,trainer:C::TRAINERS.fetch(edition)[k-1],course:k}
  }
  first=walk.call(1)
  ck(binding.trainer!(first.merge(result:2))==:retry&&!binding.exit!(first))
  ck(binding.trainer!(first.merge(result:1,true_native:true))==:won)
  ck(binding.abort!(first)&&binding.begin!(open))
  first=walk.call(1)
  ck(binding.trainer!(first)==:already_won&&binding.exit!(first))
  [2,3].each do |k|
    r=walk.call(k)
    ck(binding.trainer!(r.merge(result:1,true_native:true))==:won&&binding.exit!(r))
  end
  ck(story.direct_to_stow_arena?)
end
puts "MAPID_GALAR_G04_STOW_COURSE_STORY_BOUND_OK editions=2 courses=3 retry_preserves_wins=true native=false"
