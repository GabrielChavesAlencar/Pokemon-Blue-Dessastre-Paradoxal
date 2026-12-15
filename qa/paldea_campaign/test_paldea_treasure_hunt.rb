require_relative "test_paldea_academy_travel"
require_relative "paldea_treasure_hunt"

class TreasureHuntTest < AcademyOrientationTest
  P=PaldeaTreasureHunt
  Spot=Struct.new(:x,:y)
  def scene_at(kind,label,mid=P::CITY,ok=true)
    e=FarewellTest::Actor.new(label)
    m=FarewellTest::Map.new(mid,{4=>e})
    P.record(global:@global,map:m,event:e,id:4,kind:kind,present:->(which,school) {
      @presented<<[which,school]; ok
    })
  end
  def make_present
    @presented=[]
    welcome
    [:homeroom,:staff,:cafeteria,:director,:dorm].each { |s| assert_equal :recorded,scene(s) }
  end
  def select_yard(index)
    desk=FarewellTest::Actor.new(P::T::DESK)
    map=FarewellTest::Map.new(P::T::MAP,{1=>desk})
    P.pick_room_or_yard(global:@global,map:map,event:desk,id:1,player:Spot.new(*P::T::FRONT),
                        pick:->(_options) {index})
  end

  def test_only_after_first_night_then_announcement_then_three_invitations
    assert_equal :rest_required,scene_at(:announcement,P::YARD)
    assert_nil select_yard(5)
    make_present
    assert_equal :schoolyard,select_yard(5)
    assert_nil select_yard(6)
    assert_equal :wrong_owner,scene_at(:announcement,P::YARD,8031)
    assert_equal :announcement_required,scene_at(:invitations,P::OUTSIDE[0])
    assert_equal :postponed,scene_at(:announcement,P::YARD,P::CITY,false)
    refute P.announced?(@global)
    assert_equal :recorded,scene_at(:announcement,P::YARD)
    refute P.briefed?(@global)
    @global=Marshal.load(Marshal.dump(@global))
    assert_equal :recorded,scene_at(:invitations,P::OUTSIDE[1])
    assert_equal :already_seen,scene_at(:invitations,P::OUTSIDE[0])
    assert_equal :already_seen,scene_at(:announcement,P::YARD)
    assert P.briefed?(@global)
    assert_equal [:victory_road,:path_of_legends,:starfall_street],P::ARCS
    assert_equal [[:announcement,"Uva"],[:announcement,"Uva"],[:invitations,"Uva"]],@presented
  end

  def test_escape_schoolyard_available_before_briefing
    e=FarewellTest::Actor.new(P::EXIT)
    m=FarewellTest::Map.new(P::CITY,{1=>e})
    assert P.exit?(m,e,1,Spot.new(59,27))
    refute P.exit?(m,e,1,Spot.new(59,30))
    refute P.announced?(@global)
  end
end
