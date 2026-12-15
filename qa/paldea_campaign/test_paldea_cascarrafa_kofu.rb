require_relative "test_paldea_kofu_quest"
require_relative "paldea_cascarrafa_kofu"

class TestCascarrafaKofu < TestKofuQuest
  Gym=PaldeaCascarrafaKofu
  Avatar=Struct.new(:x,:y,:direction)
  Actor=Struct.new(:name,:x,:y)
  Player=Struct.new(:money,:heals)
  Bag=Struct.new(:pockets,:space,:fail) do
    def quantity(item); pockets[0].fetch(item,0); end
    def can_add?(*); space; end
    def add_all(item,n)
      pockets[0][item]=quantity(item)+n
      !fail
    end
  end

  def setup
    super
    @actor=Actor.new(Gym::NAME,*Gym::ACTOR)
    @map=Map.new(Gym::MAP,{7=>@actor})
    @hero=Avatar.new(*Gym::STAND,8)
    @p=Player.new(110,0)
    @bag=Bag.new([{}],false,false)
    @run=[]
  end

  def match(answer,id:7,compatible:true)
    Gym.challenge(global:@global,map:@map,event:@actor,id:id,player:@p,hero:@hero,bag:@bag,
                  battle:->(team) { @run<<team; answer },heal:->(player) { player.heals+=1 },
                  compatible:-> { compatible })
  end

  def auction
    [:desk,:guard,:kofu,:auction].each { |step| interact(step) }
    assert Gym::Q.ready_for_gym?(@global)
  end

  def test_court_uses_only_auction_win_and_owned_event
    assert_equal :trial_required,match(1)
    [:desk,:guard,:kofu].each { |step| interact(step) }
    assert_equal :auction_deferred,interact(:auction,1,[nil])
    assert_equal :trial_required,match(1)
    assert_empty @run
    assert_equal :auction_won,interact(:auction)
    assert_equal :wrong_owner,match(1,id:8)
    @hero.direction=2
    assert_equal :wrong_owner,match(1)
    @hero.direction=8
    @actor.y=37
    assert_equal :wrong_owner,match(1)
    assert_empty @run
  end

  def test_native_outcome_controls_one_badge_and_retryable_tm
    auction
    assert_equal :unfinished,match(nil)
    assert_equal :lost_retry,match(2)
    refute Gym.badge?(@global)
    assert_equal 110,@p.money
    assert_equal 1,@p.heals
    assert_equal :tm_pending,match(1)
    assert_equal 5510,@p.money
    assert Gym.badge?(@global)
    assert_equal [[:VELUZA,29,nil],[:WUGTRIO,29,nil],[:CRABOMINABLE,30,:WATER]],
                 @run.last.map { |species,level,*other| [species,level,other.last] }
    @global=Marshal.load(Marshal.dump(@global))
    @bag.space=true
    assert_equal :tm_unavailable,match(1,compatible:false)
    @bag.fail=true
    assert_equal :tm_pending,match(1)
    assert_equal 0,@bag.quantity(Gym::ITEM)
    @bag.fail=false
    assert_equal :tm_granted,match(1)
    assert_equal :already_claimed,match(1)
    assert_equal 1,@bag.quantity(Gym::ITEM)
    assert_equal 5510,@p.money
    assert_equal 3,@run.length
    assert_equal [Gym::Q::KEY,Gym::WON,Gym::TM].sort,Gym::A.current_state(@global).keys.sort
  end
end
