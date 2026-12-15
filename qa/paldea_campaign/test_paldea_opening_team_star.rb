require_relative "test_paldea_opening_north_road"
require_relative "paldea_opening_team_star"
class MesagozaStarTest < Minitest::Test
  S=PaldeaOpeningTeamStar
  Hero=Struct.new(:money,:charged)
  def setup
    duel=SecondNemonaTest.new(:unused)
    duel.setup
    duel.instance_variable_get(:@town).intro
    @global=duel.instance_variable_get(:@global)
    @prologue=duel
    @player=Hero.new(100,false)
    @bag=FarewellTest::Bag.new
    @map=FarewellTest::Map.new(S::MAP,S::NPC.each_with_index.to_h { |name,i| [i+1,FarewellTest::Actor.new(name)] })
    @calls=[]
    @heals=0
  end
  def action(phase,result=1)
    S.perform(global:@global,map:@map,event:@map.events[phase+1],id:phase+1,phase:phase,player:@player,bag:@bag,
      battle:->(i,rows) { @calls<<[i,rows.first];result },available:->(key) { key==:TERAORB },
      charge:->(h) { h.charged=true },heal:->(_) { @heals+=1 })
  end
  def test_correct_order_no_gift_on_defeat_no_repeat_after_load
    assert_equal :gate_required,action(0)
    @prologue.battle(1)
    assert_equal :earlier_phase_required,action(2)
    assert_equal :retry,action(0,2)
    assert_equal :won,action(0)
    assert_equal :earlier_phase_required,action(2)
    @bag.can_accept=false
    assert_equal :bag_full,action(1)
    @bag.can_accept=true
    assert_equal :orb_ready,action(1)
    assert @player.charged
    assert_equal :already_finished,action(1)
    assert_equal :won,action(2)
    @global,@player,@bag=Marshal.load(Marshal.dump([@global,@player,@bag]))
    assert_equal :already_finished,action(2)
    assert_equal [[0,:SHROODLE],[0,:SHROODLE],[2,:YUNGOOS]],@calls
    assert_equal [984,1,1],[@player.money,@bag.quantity(:TERAORB),@heals]
    assert S.finished?(@global)
  end
  def test_existing_genuine_orb_is_neither_duplicated_nor_free_recharged
    @prologue.battle(1)
    @bag.add_all(:TERAORB,1)
    assert_equal :won,action(0)
    assert_equal :orb_ready,action(1)
    refute @player.charged
    assert_equal 1,@bag.quantity(:TERAORB)
  end
end
