require_relative "test_paldea_treasure_hunt"
require_relative "paldea_provincial_travel"

class ProvincialTravelTest < TreasureHuntTest
  R=PaldeaProvincialTravel

  def test_both_directions_require_the_actual_briefing_and_owned_event
    check=lambda do |expected|
      R::GATES.each do |key,(id,xy,label)|
        e=FarewellTest::Actor.new(label)
        map=FarewellTest::Map.new(id,{1=>e})
        args=[@global,map,e,1,Spot.new(*xy),key]
        assert_equal expected, R.eligible?(*args)
        refute R.eligible?(@global,map,e,7,Spot.new(*xy),key)
        refute R.eligible?(@global,map,e,1,Spot.new(xy[0],xy[1]+1),key)
      end
    end
    check.call(false)
    make_present
    assert_equal :recorded,scene_at(:announcement,P::YARD)
    check.call(false)
    assert_equal :recorded,scene_at(:invitations,P::OUTSIDE[0])
    @global=Marshal.load(Marshal.dump(@global))
    check.call(true)
  end
end
