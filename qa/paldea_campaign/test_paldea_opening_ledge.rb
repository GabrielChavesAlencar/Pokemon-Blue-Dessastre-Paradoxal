require_relative "test_paldea_opening_grotto"
require_relative "paldea_opening_ledge"
class PaldeaUpperLedgeTest < Minitest::Test
  L=PaldeaOpeningLedge
  G=L::G
  A=G::A
  def setup
    t=GrottoTest.new(:unused)
    t.setup
    t.feed("violet")
    3.times { |i| t.visit(i) }
    @global=t.instance_variable_get(:@global)
    @cave=t.instance_variable_get(:@map)
    @bag=t.instance_variable_get(:@bag)
    @nemona=FarewellTest::Actor.new(L::NEMONA)
    @drop=FarewellTest::Actor.new(L::DROP)
    @map=FarewellTest::Map.new(L::MAP,{1=>@nemona,2=>@drop})
    @scene_ct=0
  end

  def call_rescue(actor=@cave.events[4])
    L.consume_rescue(global:@global,map:@cave,event:actor,id:4,
      scene:->(i,s) { @scene_ct+=1; i==3 && s==:MIRAIDON })
  end

  def gift(move=:SWIFT)
    L.gift(global:@global,bag:@bag,map:@map,event:@nemona,id:1,item_move:->(key) { move if key==:TM032 })
  end

  def test_rescue_and_persistent_gift_gate
    refute L.drop_ready?(@global,@map,@drop,2)
    assert_equal :rescue_required,gift
    refute call_rescue(@cave.events[4].dup)
    assert call_rescue
    assert call_rescue # recover a save between scene and directed transfer
    assert_equal 1,@scene_ct
    refute L.drop_ready?(@global,@map,@drop,2)
    assert_equal :wrong_item,gift(:DOUBLETEAM)
    @bag.can_accept=false
    assert_equal :bag_full,gift
    @bag.can_accept=true
    assert_equal :given,gift
    @global,@bag=Marshal.load(Marshal.dump([@global,@bag]))
    assert_equal :already_given,gift
    assert_equal 1,@bag.quantity(:TM032)
    refute call_rescue
    assert L.drop_ready?(@global,@map,@drop,2)
    refute L.drop_ready?(@global,@map,@drop.dup,2)
  end
end
