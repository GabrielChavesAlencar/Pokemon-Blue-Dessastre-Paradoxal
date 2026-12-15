require_relative "test_paldea_opening_ledge"
require_relative "paldea_opening_arven"
class FirstArvenTest < Minitest::Test
  R=PaldeaOpeningArven
  F=R::A
  def setup
    t=PaldeaUpperLedgeTest.new(:unused)
    t.setup
    t.call_rescue
    t.gift
    @global=t.instance_variable_get(:@global)
    @player=StructPlayer.new(3100,[:starter,:lechonk])
    @bag=t.instance_variable_get(:@bag)
    @actor=FarewellTest::Actor.new(R::NAME)
    @map=FarewellTest::Map.new(R::MAP,{1=>@actor})
    @battles=0
    @recover=0
  end
  StructPlayer=Struct.new(:money,:party)
  def meet(result:1,register:->(key) { key },actor:@actor)
    R.run(global:@global,map:@map,event:actor,id:1,player:@player,bag:@bag,
      battle:-> { @battles+=1; result },register:register,recover:->(_) { @recover+=1 })
  end
  def test_win_persists_without_repeating_battle_if_bag_full
    @bag.can_accept=false
    assert_equal :bag_full,meet
    assert_equal 3400,@player.money
    assert_equal 1,@battles
    refute R.finished?(@global)
    @global,@bag,@player=Marshal.load(Marshal.dump([@global,@bag,@player]))
    @bag.can_accept=true
    assert_equal :ball_given,meet
    assert R.finished?(@global)
    assert_equal 1,@bag.quantity(:PALDEA_MIRAIDON_BALL)
    assert_equal 0,@bag.quantity(:PALDEA_KORAIDON_BALL)
    assert_equal [:starter,:lechonk],@player.party
    assert_equal 1,@battles
    assert_equal 3400,@player.money
    assert_equal :already_finished,meet
  end
  def test_loss_or_skip_does_not_advance
    refute R.finished?(@global)
    assert_equal :retry,meet(result:2)
    assert_equal :unfinished,meet(result:nil)
    assert_equal 1,@recover
    assert_equal 3100,@player.money
    assert_equal 0,@bag.quantity(:PALDEA_MIRAIDON_BALL)
    refute R.finished?(@global)
  end
  def test_wrong_owner_or_missing_ledge
    assert_equal :wrong_owner,meet(actor:@actor.dup)
    state=F.current_state(@global).merge(R::L::GIFT=>false)
    @global.instance_variable_set(F::STORE,state)
    assert_equal :ledge_required,meet
    assert_equal 0,@battles
  end
end
