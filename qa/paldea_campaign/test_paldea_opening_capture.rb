require_relative "test_paldea_opening_farewell"
require_relative "paldea_opening_capture"
class PaldeaCaptureTest < Minitest::Test
  C=PaldeaOpeningCapture
  A=PaldeaOpeningStarter
  def setup
    @state=Object.new
    @state.instance_variable_set(A::STORE,{
      A::Fact::KEY=>{"schema"=>A::Fact::SCHEMA,"species"=>"FUECOCO","origin"=>A::Fact::OWNER,"map"=>8000},
      "nemona_beach_result"=>"win","nemona_beach_dex"=>true,"mom_farewell"=>true})
    @actor=FarewellTest::Actor.new(C::NPC)
    @map=FarewellTest::Map.new(C::MAP,{2=>@actor})
    @bag=FarewellTest::Bag.new
    @calls=0
    @cues=[]
    @recover=0
  end

  def run_tutorial(id:2,verdict:4,&block)
    C.run(global:@state,bag:@bag,map:@map,event:@actor,id:id,
      battle:-> { @calls+=1; block&.call; verdict },
      announce:->(cue) { @cues << cue },recover:-> { @recover+=1 })
  end

  def test_capture_one_gift_each_and_reload
    assert_equal :done,run_tutorial { @bag.pockets[0][:POKEBALL]-=1 }
    assert_equal 14,@bag.quantity(:POKEBALL)
    assert_equal [:initial],@cues
    @state,@bag=Marshal.load(Marshal.dump([@state,@bag]))
    assert C.finished?(@state)
    assert_equal :already_done,run_tutorial
    assert_equal 1,@calls
    assert_equal 14,@bag.quantity(:POKEBALL)
  end

  def test_no_advance_on_ko_loss_escape_or_skip
    [1,2,3,nil].each { |n| assert_equal :retry,run_tutorial(verdict:n) }
    assert_equal 1,@recover
    assert_equal 5,@bag.quantity(:POKEBALL)
    refute C.finished?(@state)
    @bag.pockets[0][:POKEBALL]=0
    assert_equal :done,run_tutorial { @bag.pockets[0][:POKEBALL]-=1 }
    assert_equal 10,@bag.quantity(:POKEBALL)
    assert_equal [:initial,:retry_ball],@cues
  end

  def test_post_capture_full_bag_does_not_repeat_encounter
    assert_equal :extra_bag_full,run_tutorial { @bag.can_accept=false }
    refute C.finished?(@state)
    @state,@bag=Marshal.load(Marshal.dump([@state,@bag]))
    @bag.can_accept=true
    assert_equal :done,run_tutorial
    assert_equal 1,@calls
    assert_equal 15,@bag.quantity(:POKEBALL)
  end

  def test_unowned_npc_farewell_and_initial_capacity
    assert_equal :wrong_owner,run_tutorial(id:3)
    @bag.fail_item=:POKEBALL
    assert_equal :initial_bag_full,run_tutorial
    assert_equal 0,@bag.quantity(:POKEBALL)
    refute C.finished?(@state)
    @state.instance_variable_set(A::STORE,A.current_state(@state).merge("mom_farewell"=>false))
    assert_equal :farewell_required,run_tutorial
    assert_equal 0,@calls
  end
end
