require_relative "test_paldea_kofu_quest"
require_relative "paldea_gym_battle_kit"
require_relative "paldea_alfornada_tulip"

class TestAlfornadaTulip < Minitest::Test
  Q=PaldeaAlfornada
  Map=Struct.new(:map_id,:events)
  Actor=Struct.new(:name,:x,:y)
  Player=Struct.new(:money)
  Bag=Struct.new(:pockets,:room) do
    def quantity(key); pockets[0].fetch(key,0); end
    def can_add?(*); room; end
    def add_all(key,n); pockets[0][key]=quantity(key)+n; true; end
  end

  def setup
    @world=Object.new
    @world.instance_variable_set(:@briefed,true)
    @money=Player.new(500)
    @fights=[]
    @ready=true
    @rest=0
  end

  def act(key,elapsed:1,answer:nil,outcome:1,mid:8010)
    event=Actor.new("Paldea: #{Q::LABELS.fetch(key)} [QA]",1,2)
    Q.step(world:@world,map:Map.new(mid,{1=>event}),event:event,id:1,role:key,player:@money,
      quiz:->(emotion) { [answer || emotion,elapsed] }, party_ready:-> { @ready },
      fight:->(role,name,team) { @fights<<[role,name,team]; outcome },heal:-> { @rest+=1 })
  end

  def test_two_real_sets_two_trainers_and_reward_with_defeats
    assert_equal :wrong_owner,act(:clerk,mid:8009)
    assert_equal :wrong_phase,act(:dendra)
    assert_equal :registered,act(:clerk)
    @ready=false
    assert_equal :no_party,act(:dendra)
    @ready=true
    assert_equal :wrong_emotion,act(:dendra,elapsed:16)
    assert_equal :wrong_emotion,act(:dendra,answer: :anger)
    assert_equal :wrong_phase,act(:tulip)
    assert_equal :set_complete,act(:dendra,elapsed:15)
    assert_equal :lost_retry,act(:emily,outcome:2)
    assert_equal 500,@money.money
    assert_equal 1,@rest
    assert_equal :won,act(:emily)
    @world=Marshal.load(Marshal.dump(@world))
    assert_equal :wrong_phase,act(:rafael)
    assert_equal :set_complete,act(:dendra)
    assert_equal :unfinished,act(:rafael,outcome:4)
    assert_equal :won,act(:rafael)
    refute Q.badge?(@world)
    assert_equal :won,act(:tulip)
    assert_equal 20640,@money.money
    assert Q.badge?(@world)
    pack=Bag.new([{}],false)
    assert_equal :bag_full,Q.prize(@world,pack,-> { true })
    pack.room=true
    assert_equal :granted,Q.prize(@world,pack,-> { true })
    assert_equal :already_claimed,Q.prize(@world,pack,-> { true })
    assert_equal 1,pack.quantity(Q::REWARD)
  end

  def test_strict_timer_and_original_ace
    refute Q.correct?(:joy,[:joy,-0.1])
    refute Q.correct?(:joy,[:joy,Float::INFINITY])
    refute Q.correct?(:joy,[:joy,Float::NAN])
    refute Q.correct?(:joy,[:surprise,1])
    assert Q.correct?(:joy,[:joy,15])
    assert_equal [:FLORGES,45,:FLOWERVEIL,[:PSYCHIC,:MOONBLAST,:PETALBLIZZARD],1,:PSYCHIC],Q::TEAMS[:tulip][2].last
  end
end
