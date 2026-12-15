require_relative "test_paldea_opening_lighthouse"
require_relative "paldea_opening_south_road"
class SouthRoadTest < Minitest::Test
  S=PaldeaOpeningSouthRoad
  H=S::L
  def test_all_four_directions_require_the_live_lookout_sequence
    s=LighthouseEventsTest.new(:unused);s.setup
    g=s.instance_variable_get(:@state)
    events=S::LABELS.flat_map { |id,names| names.map { |name|
      a=FarewellTest::Actor.new(name)
      [FarewellTest::Map.new(id,{7=>a}),a] } }
    events.each { |m,a| refute S.ready?(g,m,a,7) }
    assert_equal :ball_given,s.instance_variable_get(:@arven).meet
    events.each { |m,a| refute S.ready?(g,m,a,7) }
    assert_equal :viewed,s.view
    g=Marshal.load(Marshal.dump(g))
    events.each do |m,a|
      assert S.ready?(g,m,a,7)
      refute S.ready?(g,m,a.dup,7)
      refute S.ready?(g,m,a,6)
      other=FarewellTest::Map.new(8000,{7=>a})
      refute S.ready?(g,other,a,7)
    end
  end
end
