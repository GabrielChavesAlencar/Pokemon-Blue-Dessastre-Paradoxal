require_relative "test_paldea_kofu_quest"
require_relative "paldea_levincia_stream"
require_relative "paldea_levincia_iono"

class TestLevincia < Minitest::Test
  L=PaldeaLevinciaStream
  I=PaldeaLevinciaIono
  Actor=Struct.new(:name,:x,:y)
  Map=Struct.new(:map_id,:events)
  Hero=Struct.new(:x,:y,:direction)
  Wallet=Struct.new(:money,:heals)
  Bag=Struct.new(:pockets,:space) do
    def can_add?(*); space; end
    def quantity(k); pockets[0].fetch(k,0); end
    def add_all(k,n); pockets[0][k]=quantity(k)+n; true; end
  end

  def setup
    @world=Object.new
    @world.instance_variable_set(:@briefed,true)
    @wallet=Wallet.new(100,0)
    @bag=Bag.new([{}],false)
    @fights=[]
  end

  def enter(role,outcome=1,owner=8005,facing=8)
    a=Actor.new(L::LABELS.fetch(role),5,6)
    L.step(world:@world,map:Map.new(owner,{7=>a}),event:a,id:7,hero:Hero.new(5,7,facing),
      role:role,player:@wallet,battle:->(key) { @fights<<key; outcome },heal:->(p) { p.heals+=1 })
  end

  def leader(outcome=1)
    e=Actor.new(I::NAME,*I::ACTOR)
    I.challenge(global:@world,map:Map.new(8005,{8=>e}),event:e,id:8,player:@wallet,
      hero:Hero.new(*I::STAND,8),bag:@bag,battle:->(team) { @fights<<team; outcome },
      heal:->(p) { p.heals+=1 },compatible:-> { true })
  end

  def test_interleaving_retry_and_leader_after_the_report
    assert_equal :trial_required,leader
    assert_equal :wrong_owner,enter(:desk,1,8004)
    assert_equal :wrong_owner,enter(:desk,1,8005,2)
    assert_equal :earlier_step,enter(:michael)
    assert_equal 1,enter(:desk)
    refute L.court_access?(@world)
    assert_equal 2,enter(:street)
    assert_equal :lost_retry,enter(:marti,2)
    assert_equal 100,@wallet.money
    assert_equal 1,@wallet.heals
    assert_equal :earlier_step,enter(:center)
    assert_equal 3,enter(:marti)
    assert_equal 3180,@wallet.money
    assert_equal :earlier_step,enter(:marti)
    assert_equal 4,enter(:center)
    assert_equal :unfinished,enter(:michael,0)
    assert_equal 5,enter(:michael)
    assert L.court_access?(@world)
    assert_equal 6260,@wallet.money
    @world=Marshal.load(Marshal.dump(@world))
    assert_equal 6,enter(:court)
    refute L.complete?(@world)
    assert_equal :trial_required,leader
    assert_equal 7,enter(:desk)
    assert L.complete?(@world)
    assert_equal :lost_retry,leader(2)
    assert_equal 6260,@wallet.money
    assert_equal :tm_pending,leader
    assert_equal 10580,@wallet.money
    @world=Marshal.load(Marshal.dump(@world))
    @bag.space=true
    assert_equal :tm_granted,leader
    assert_equal :already_claimed,leader
    assert_equal 1,@bag.quantity(I::ITEM)
    assert_equal [:marti,:marti,:michael,:michael],@fights.first(4)
    assert_equal [[:WATTREL,23,nil],[:BELLIBOLT,23,nil],[:LUXIO,23,nil],[:MISMAGIUS,24,:ELECTRIC]],
      @fights.last.map { |x| [x[0],x[1],x[-1]] }
    assert_equal 6,@fights.length
    assert_equal [I::TM,I::WON,L::KEY].sort,L::A.current_state(@world).keys.sort
  end
end
