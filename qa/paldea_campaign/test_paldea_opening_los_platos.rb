require_relative "test_paldea_opening_south_road"
require_relative "paldea_opening_los_platos"
class FirstLosPlatosTest < Minitest::Test
  P=PaldeaOpeningLosPlatos
  A=P::A
  Party=Struct.new(:party,:healed) { def heal_party; self.healed+=1;end }
  def setup
    arc=LighthouseEventsTest.new(:unused)
    arc.setup
    arc.instance_variable_get(:@arven).meet
    arc.view
    @state=arc.instance_variable_get(:@state)
    @map=FarewellTest::Map.new(P::MAP,{1=>FarewellTest::Actor.new(P::NEMONA),2=>FarewellTest::Actor.new(P::NURSE)})
    @player=Party.new([:starter],0)
  end
  def intro(confirm=true)
    P.tutorial(global:@state,map:@map,event:@map.events[1],id:1,explain:-> { confirm })
  end
  def heal(confirm=true,still=true)
    P.heal(global:@state,map:@map,event:@map.events[2],id:2,player:@player,confirm:-> { confirm },still_here:-> { still })
  end
  def test_once_only_and_existing_wallet_kept
    a=A.current_state(@state)
    @state.instance_variable_set(A::STORE,a.merge(P::WALLET=>12,P::MATERIALS=>{"RALTS_DUST"=>3,"OTHER"=>1}))
    assert_equal :pending,intro(false)
    assert_equal [12,{"RALTS_DUST"=>3,"OTHER"=>1}],P.wallet(A.current_state(@state))
    assert_equal :visited,intro
    @state=Marshal.load(Marshal.dump(@state))
    assert_equal :already_visited,intro
    assert_equal [5012,{"MANKEY_FUR"=>10,"RALTS_DUST"=>13,"WOOPER_SLIME"=>10,"OTHER"=>1}],
                 P.wallet(A.current_state(@state))
  end
  def test_nurse_never_grants_tutorial_or_moves_checkpoint
    assert_equal :tutorial_required,heal
    intro
    assert_equal :declined,heal(false)
    assert_equal :wrong_owner,heal(true,false)
    before=A.current_state(@state)
    2.times { assert_equal :healed,heal }
    assert_equal 2,@player.healed
    assert_equal before,A.current_state(@state)
  end
  def test_negative_wallet_not_silently_replaced
    @state.instance_variable_set(A::STORE,A.current_state(@state).merge(P::WALLET=>-2))
    assert_equal :bad_wallet,intro
    refute P.visited?(@state)
  end
end
