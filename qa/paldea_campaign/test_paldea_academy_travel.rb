require_relative "test_paldea_academy_orientation"
require_relative "paldea_academy_travel"

class AcademyTravelTest < AcademyOrientationTest
  T=PaldeaAcademyTravel
  Spot=Struct.new(:x,:y)

  def choose(pos, owner:true, player:Spot.new(*T::FRONT))
    desk=FarewellTest::Actor.new(T::DESK)
    map=FarewellTest::Map.new(T::MAP,{42=>desk})
    T.choose(global:@global,map:map,event:owner ? desk : FarewellTest::Actor.new(T::DESK),
             id:42,player:player,pick:->(labels) { @labels=labels; pos })
  end

  def test_menu_only_lists_scenes_eligible_on_the_current_save
    assert_nil choose(0)
    welcome
    assert_equal :homeroom,choose(0)
    assert_equal ["Sala 1-A","Voltar"],@labels
    [-1,nil,"0",1,99].each { |pos| assert_nil choose(pos) }
    assert_nil choose(0,owner:false)
    assert_nil choose(0,player:Spot.new(30,10))
    scene(:homeroom)
    assert_equal [:homeroom,:staff,:cafeteria],T.options(@global)
    scene(:cafeteria)
    refute_includes T.options(@global),:director
    scene(:staff)
    assert_equal :director,choose(3)
    refute_includes T.options(@global),:dorm
    scene(:director)
    assert_equal :dorm,choose(4)
    @global=Marshal.load(Marshal.dump(@global))
    assert_equal :dorm,choose(4)
  end

  def test_rooms_return_without_reward_or_story_prerequisite
    T::LANDINGS.each do |phase,coords|
      e=FarewellTest::Actor.new(T.label(phase))
      map=FarewellTest::Map.new(T::MAP,{6=>e})
      spot=Spot.new(*coords)
      assert T.can_return?(map,e,6,spot,phase)
      refute T.can_return?(map,e,6,spot,:unknown)
      refute T.can_return?(map,e,6,Spot.new(0,0),phase)
      refute T.can_return?(FarewellTest::Map.new(8002,{6=>e}),e,6,spot,phase)
    end
  end
end
