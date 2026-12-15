require_relative "test_paldea_opening_arven"
require_relative "paldea_opening_lighthouse"
class LighthouseEventsTest < Minitest::Test
  H=PaldeaOpeningLighthouse
  def setup
    @arven=FirstArvenTest.new(:unused)
    @arven.setup
    @state=@arven.instance_variable_get(:@global)
    @map=FarewellTest::Map.new(H::MAP,{
      1=>FarewellTest::Actor.new(H::TOP),2=>FarewellTest::Actor.new(H::DOWN),
      3=>FarewellTest::Actor.new(H::NEMONA)
    })
    @n=0
  end
  def view(confirm=true)
    H.view(global:@state,map:@map,event:@map.events[3],id:3,narrate:-> { @n+=1; confirm })
  end
  def check_gates(expected)
    assert_equal expected,!!H.climb_ready?(@state,@map,@map.events[1],1,H::TOP)
    assert_equal expected,!!H.climb_ready?(@state,@map,@map.events[2],2,H::DOWN)
    refute H.climb_ready?(@state,@map,@map.events[1],1,H::DOWN)
  end
  def test_true_arven_reward_gates_both_ladders_and_lookout
    check_gates(false)
    assert_equal :arven_required,view
    assert_equal :ball_given,@arven.meet
    check_gates(true)
    assert_equal :pending,view(false)
    refute H.viewed?(@state)
    assert_equal :viewed,view
    @state=Marshal.load(Marshal.dump(@state))
    assert H.viewed?(@state)
    assert_equal :already_viewed,view
    assert_equal 2,@n
  end
  Types=Class.new do
    Entry=Struct.new(:real_name,:gender,:base_money,:flags)
    attr_reader :writes
    def initialize; @data={};@writes=0;end
    def exists?(id); @data.key?(id);end
    def get(id); @data.fetch(id);end
    def register(row)
      @writes+=1
      @data[row[:id]]=Entry.new(*row.values_at(:real_name,:gender,:base_money,:flags))
    end
  end
  def test_assets_and_type_collision
    types=Types.new
    refute H.register_arven(types,->(_) { nil })
    assert H.register_arven(types,->(_) { true })
    assert H.register_arven(types,->(_) { true })
    assert_equal 1,types.writes
    types.get(H::R::TYPE).real_name="Wrong"
    refute H.register_arven(types,->(_) { true })
    assert_equal 1,types.writes
  end
end
