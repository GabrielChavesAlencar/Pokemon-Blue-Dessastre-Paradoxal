require_relative "../scripts/regions/GalarFourthBadgeMural"

def check(ok)
  raise "Galar authored transition fixture failed" unless ok
end

story_module=BlueGalarFourthBadgeMural
meta=Object.new
hero=Struct.new(:id).new(123)
$PokemonGlobal,$player=meta,hero
test_signer=Object.new
proof=lambda{|action,**more|{signer:test_signer,action:action}.merge(more)}
verify=lambda{|action,receipt,_old|receipt[:signer].equal?(test_signer)&&receipt[:action]==action}
x=story_module.build(meta:meta,player:hero,owner:123,starter:456,edition: :sword,verify:verify)
check(x && x.entry_to_glimwood? && !x.through_glimwood?)
check(!x.contact(:begin_mission,{}))
check(x.contact(:begin_mission,proof.call(:begin_mission)))
check(!x.contact(:course_exit,proof.call(:course_exit,course:1)))
check(x.contact(:course_trainer_victory,proof.call(:course_trainer_victory,result:1)))
check(x.contact(:leave_or_lose_course,proof.call(:leave_or_lose_course)))
check(x.contact(:begin_mission,proof.call(:begin_mission)))
check(!x.contact(:course_trainer_victory,proof.call(:course_trainer_victory,result:1)))
check(x.contact(:course_exit,proof.call(:course_exit,course:1)))
[2,3].each do |course|
  check(x.contact(:course_trainer_victory,proof.call(:course_trainer_victory,result:1)))
  check(x.contact(:course_exit,proof.call(:course_exit,course:course)))
end
check(x.direct_to_stow_arena?)
check(!x.contact(:leader_win,proof.call(:leader_win,result:2,leader: :BEA)))
check(!x.contact(:leader_win,proof.call(:leader_win,result:1,leader: :ALLISTER)))
check(x.contact(:leader_win,proof.call(:leader_win,result:1,leader: :BEA)))
check(!x.through_glimwood?)
check(x.contact(:badge_reward,proof.call(:badge_reward,badge: :GALAR_FIGHTING_BADGE,reward: :BLUE_GALAR_TM42_REVENGE)))
check(!x.through_glimwood?)
check(!x.contact(:mural,proof.call(:mural,result:1,native_scene_complete:false)))
check(x.contact(:mural,proof.call(:mural,result:1,native_scene_complete:true)) && x.through_glimwood?)
check(!x.contact(:mural,proof.call(:mural,result:1,native_scene_complete:true)))
check(!x.opal_badge?)
check(x.contact(:opal_win,proof.call(:opal_win,result:1,leader: :OPAL)))
check(!x.opal_badge?)
check(x.contact(:opal_badge,proof.call(:opal_badge,badge: :GALAR_FAIRY_BADGE)))
check(x.opal_badge?)
check(story_module.quiz_effect(:trainer_a,1,:STEEL)==[[:ATTACK,:SPECIAL_ATTACK],1])
check(story_module.quiz_effect(:opal,4,:PURPLE)==[[:DEFENSE,:SPECIAL_DEFENSE],2])
check(story_module.quiz_effect(:opal,8,:AGE88)==[[:ATTACK,:SPECIAL_ATTACK],-2])
check(!story_module.quiz_effect(:opal,2,:PURPLE))
$player=Struct.new(:id).new(123)
check(!x.through_glimwood?)
puts "MAPID_GALAR_G04_STOW_MURAL_OPAL_SOURCE_FIXTURE_OK native=false"
