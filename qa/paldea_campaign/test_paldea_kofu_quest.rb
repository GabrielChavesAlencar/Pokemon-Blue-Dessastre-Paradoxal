require "minitest/autorun"
module PaldeaTreasureHunt
  module A
    STORE=:@paldea_test_state
    def self.current_state(g); g.instance_variable_get(STORE)||{}; end
  end
  module F
    def self.owner?(m,e,i,n); m.events[i].equal?(e) && e.name==n; end
  end
  def self.briefed?(g); g.instance_variable_get(:@briefed)==true; end
end
require_relative "paldea_kofu_test"

class TestKofuQuest < Minitest::Test
  K=PaldeaKofuTest
  Event=Struct.new(:name)
  Map=Struct.new(:map_id,:events)

  def setup
    @global=Object.new
    @global.instance_variable_set(:@briefed,true)
    @resets=0
  end

  def interact(step,battle=1,answers=[0,1],mapid=nil)
    mid,name=K::MAPS.fetch(step)
    e=Event.new(name)
    m=Map.new(mapid||mid,{7=>e})
    queue=answers.dup
    K.do_step(global:@global,map:m,event:e,id:7,step:step,battle:-> { battle },
              choose:->(_game,_legal) { queue.shift },reset:-> { @resets+=1 })
  end

  def test_wallet_apprentice_auction_and_persistence
    assert_equal :earlier_phase_required,interact(:auction)
    assert_equal :wrong_owner,interact(:desk,1,[],8007)
    assert_equal :carrying_wallet,interact(:desk)
    assert_equal :already_done,interact(:desk)
    assert_equal :lost_retry,interact(:guard,2)
    assert_equal 1,@resets
    refute K.ready_for_gym?(@global)
    assert_equal :guard_defeated,interact(:guard)
    assert_equal :auction_ready,interact(:kofu)
    assert_equal :auction_deferred,interact(:auction,1,[0,nil])
    assert_equal :auction_ready,K.state(@global)[:stage]
    assert_equal :auction_won,interact(:auction)
    @global=Marshal.load(Marshal.dump(@global))
    assert K.ready_for_gym?(@global)
    assert_equal 35_000,K.state(@global)[:paid]
    assert_equal :already_done,interact(:auction)
    assert_equal [K::KEY],K::A.current_state(@global).keys
  end

  def test_valid_bidding_breaks_no_budget_or_state
    wins=[0,1].repeated_permutation(3).flat_map do |seq|
      (0..3).map { |i| K.simulate(seq.first(i)) }
    end.compact
    assert_equal [35_000,40_000,45_000,50_000],wins.uniq.sort
    assert_equal 50_000,K.simulate([0,0,1])
    assert_nil K.simulate([0,2])
    assert_nil K.simulate([0,1,0])
    @global.instance_variable_set(:@briefed,false)
    assert_equal :briefing_required,interact(:desk)
  end
end
