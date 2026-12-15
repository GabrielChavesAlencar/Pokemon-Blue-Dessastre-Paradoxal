require_relative "test_paldea_opening_cove"
require_relative "paldea_opening_cove_path"
class PaldeaCovePathTest < Minitest::Test
  P=PaldeaOpeningCovePath
  V=P::V
  A=P::A
  def set_scene
    h=PaldeaOpeningCoveTest.new(:unused)
    h.setup
    [h.instance_variable_get(:@global),h.instance_variable_get(:@map),
     h.instance_variable_get(:@npc),h.instance_variable_get(:@bag)]
  end
  def test_binding_requires_live_tutorial_and_forbids_swap
    g,=set_scene
    refute P.bind_edition(g,"scarlet",->(_) { false })
    assert_nil V.companion(g)
    assert P.bind_edition(g,"violet",->(_) { true })
    assert_equal :MIRAIDON,V.companion(g)
    refute P.bind_edition(g,"scarlet",->(_) { true })
    g=Marshal.load(Marshal.dump(g))
    assert_equal :MIRAIDON,V.companion(g)
    refute V.fed?(g)
  end
  def test_both_mouths_need_exact_actor_and_sandwich
    g,m,n,bag=set_scene
    P.bind_edition(g,"scarlet",->(_) { true })
    doors=P::THRESHOLDS.map { |id,name| [FarewellTest::Map.new(id,{1=>FarewellTest::Actor.new(name)}),1] }
    doors.each { |map,id| refute P.mouth_ready?(g,map,map.events[id],id) }
    assert_equal :fed,V.contact(global:g,bag:bag,map:m,event:n,id:5,edition:nil,
      species_available:->(_) { true },accept:->(_) { true })
    doors.each do |map,id|
      assert P.mouth_ready?(g,map,map.events[id],id)
      refute P.mouth_ready?(g,map,map.events[id].dup,id)
    end
  end
end
