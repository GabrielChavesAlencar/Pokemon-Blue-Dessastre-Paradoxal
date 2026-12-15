require_relative "test_paldea_opening_cove_path"
require_relative "paldea_opening_grotto"

class GrottoTest < Minitest::Test
  G=PaldeaOpeningGrotto
  V=G::V
  A=G::A
  def setup
    h=PaldeaOpeningCoveTest.new(:unused)
    h.setup
    @global=h.instance_variable_get(:@global)
    @bag=h.instance_variable_get(:@bag)
    @cove=h.instance_variable_get(:@map)
    @dragon=h.instance_variable_get(:@npc)
    @events=G::ROLES.each_with_index.to_h { |name,i| [i+1,FarewellTest::Actor.new(name)] }
    @map=FarewellTest::Map.new(G::MAP,@events)
    @scenes=[]
  end
  def feed(edition)
    assert_equal :fed,V.contact(global:@global,bag:@bag,map:@cove,event:@dragon,id:5,
      edition:edition,species_available:->(_) { true },accept:->(_) { true })
  end
  def visit(i,actor:@events[i+1],finish:true)
    G.record(global:@global,map:@map,event:actor,id:i+1,index:i,scene:->(idx,s) {
      @scenes << [idx,s]
      finish
    })
  end
  def test_each_version_and_entire_order_no_duplicates_after_reload
    V::VARIANTS.each do |edition,species|
      setup
      assert_equal :cove_required,visit(0)
      feed(edition)
      assert_equal :wrong_owner,visit(0,actor:@events[1].dup)
      assert_equal :earlier_scene_required,visit(3)
      4.times do |i|
        refute G.rescued?(@global)
        assert_equal :advanced,visit(i)
        @global=Marshal.load(Marshal.dump(@global))
        assert_equal :already_seen,visit(i)
      end
      assert G.rescued?(@global)
      assert_equal (0..3).map { |i| [i,species] },@scenes
    end
  end
  def test_interruption_keeps_event_pending
    feed("scarlet")
    assert_equal :pending,visit(0,finish:false)
    assert_equal :earlier_scene_required,visit(1)
    assert_equal :advanced,visit(0)
  end
end
