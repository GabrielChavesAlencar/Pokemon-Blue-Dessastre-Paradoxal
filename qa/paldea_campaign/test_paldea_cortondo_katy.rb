require_relative "test_paldea_cortondo_olive"
require_relative "paldea_cortondo_katy"

class TestCortondoKaty < TestCortondoOlive
  K=PaldeaCortondoKaty
  Money=Struct.new(:money,:heals)
  Bag=Struct.new(:pockets,:space,:mutate_then_fail) do
    def quantity(id); pockets[0].fetch(id,0); end
    def can_add?(_id,_count); space; end
    def add_all(id,count)
      pockets[0][id]=quantity(id)+count
      !mutate_then_fail
    end
  end

  def setup
    super
    @player=Money.new(110,0)
    @leader=Event.new(K::NAME,30,14)
    @map.events[7]=@leader
    @bag=Bag.new([{}],false,false)
    @results=[]
  end

  def pass_trial
    assert_equal :registered,reg
    assert_equal :started,start
    12.times { assert_equal :pushed,push(6) }
    assert_equal :passed,push(2)
  end

  def try_match(decision,id=7,tm:true,face:8)
    K.challenge(global:@world,map:@map,event:@leader,id:id,player:@player,hero:Player.new(30,15,face),
                bag:@bag,battle:->(team) { @results<<team; decision },
                heal:->(p) { p.heals+=1 },compatible:-> { tm })
  end

  def test_before_trial_and_wrong_event_never_start_a_battle
    assert_equal :trial_required,try_match(1)
    pass_trial
    assert_equal :wrong_owner,try_match(1,6)
    assert_equal :wrong_owner,try_match(1,7,face:2)
    assert_empty @results
    refute K.badge?(@world)
    assert_equal 110,@player.money
  end

  def test_defeat_retry_single_win_and_deferred_reward_survive_save
    pass_trial
    assert_equal :lost_retry,try_match(2)
    assert_equal 1,@player.heals
    refute K.badge?(@world)
    assert_equal 110,@player.money
    assert_equal :tm_pending,try_match(1)
    assert_equal 2810,@player.money
    assert K.badge?(@world)
    assert_equal [[:NYMBLE,14,nil],[:TAROUNTULA,14,nil],[:TEDDIURSA,15,:BUG]],
        @results.last.map { |p| [p[0],p[1],p.last] }
    @world=Marshal.load(Marshal.dump(@world))
    @bag.space=true
    @bag.mutate_then_fail=true
    assert_equal :tm_pending,try_match(1)
    assert_equal 0,@bag.quantity(K::ITEM)
    @bag.mutate_then_fail=false
    assert_equal :tm_unavailable,try_match(1,7,tm:false)
    assert_equal :tm_granted,try_match(1)
    assert_equal :already_claimed,try_match(1)
    assert_equal 1,@bag.quantity(K::ITEM)
    assert_equal 2,@results.length
    assert_equal 2810,@player.money
    # No native/global badge slot was written.
    assert_equal [K::TM,K::WON,O::KEY].sort,O::A.current_state(@world).keys.sort
  end
end
