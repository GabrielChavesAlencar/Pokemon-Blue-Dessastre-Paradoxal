require_relative "test_paldea_opening_los_platos"
require_relative "paldea_opening_beach_battle"
require_relative "paldea_opening_mesagoza_gate"
class SecondNemonaTest < Minitest::Test
  G=PaldeaOpeningMesagozaGate
  A=G::A
  Cash=Struct.new(:money)
  def setup
    t=FirstLosPlatosTest.new(:unused)
    t.setup
    @town=t
    @global=t.instance_variable_get(:@state)
    @bag=FarewellTest::Bag.new
    @cash=Cash.new(500)
    @actor=FarewellTest::Actor.new(G::NAME)
    @map=FarewellTest::Map.new(8012,{1=>@actor})
    @calls=0
    @heals=0
  end
  def battle(result)
    G.run(global:@global,map:@map,event:@actor,id:1,player:@cash,bag:@bag,
      battle:->(teams) { @calls+=1; @teams=teams; result },heal:->(_) { @heals+=1 })
  end
  def test_three_lineups
    %w[SPRIGATITO FUECOCO QUAXLY].zip([:QUAXLY,:SPRIGATITO,:FUECOCO]).each do |initial,lead|
      team=G.roster(initial)
      assert_equal [lead,8],[team[0][0],team[0][1]]
      assert_nil team[0][-1]
      assert_equal [:PAWMI,9,:STATIC,[:THUNDERSHOCK],:ELECTRIC],team[1]
    end
  end
  def test_gift_capacity_does_not_hold_gate_or_replay_battle
    assert_equal :town_required,battle(1)
    @town.intro
    assert_equal :unfinished,battle(nil)
    refute G.ready?(@global)
    @bag.can_accept=false
    assert_equal :pending_revives,battle(1)
    assert_equal 1040,@cash.money
    assert G.ready?(@global)
    @global,@bag,@cash=Marshal.load(Marshal.dump([@global,@bag,@cash]))
    @bag.can_accept=true
    assert_equal :revives_granted,battle(1)
    assert_equal :already_finished,battle(1)
    assert_equal 2,@calls
    assert_equal 3,@bag.quantity(:REVIVE)
    assert_equal 1040,@cash.money
    G::LABELS.each do |mid,label|
      gate=FarewellTest::Actor.new(label)
      map=FarewellTest::Map.new(mid,{7=>gate})
      assert G.gate_ready?(@global,map,gate,7)
      refute G.gate_ready?(@global,map,gate.dup,7)
    end
  end
  def test_legitimate_loss_advances_without_money_revive_or_rebattle
    @town.intro
    assert_equal :lost_continues,battle(2)
    assert G.ready?(@global)
    assert_equal :no_prize,battle(1)
    assert_equal [1,1,500,0],[@calls,@heals,@cash.money,@bag.quantity(:REVIVE)]
  end
end
