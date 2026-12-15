require_relative "test_paldea_kofu_quest"
require_relative "paldea_gym_battle_kit"
require_relative "paldea_montenevera_ryme"

class TestMonteneveraRyme < Minitest::Test
  Q=PaldeaMontenevera
  Actor=Struct.new(:name,:x,:y)
  Map=Struct.new(:map_id,:events)
  Player=Struct.new(:money)
  Bag=Struct.new(:pockets,:space) do
    def quantity(key); pockets[0].fetch(key,0); end
    def can_add?(*); space; end
    def add_all(key,n); pockets[0][key]=quantity(key)+n; true; end
  end
  Fellow=Struct.new(:index,:hp,:raised) do
    def fainted?; hp<=0; end
    def pbCanRaiseStatStage?(*); !fainted?; end
    def pbRaiseStatStage(kind,count,_source); raised<<[kind,count]; end
  end
  BattleRecord=Struct.new(:enemy,:battlers,:msgs) do
    def pbParty(index); index==1 ? enemy : []; end
    def pbDisplay(text); msgs<<text; end
  end

  def setup
    @world=Object.new
    @world.instance_variable_set(:@briefed,true)
    @money=Player.new(10)
    @team=2
    @battle=[]
    @healed=0
  end

  def act(key,outcome=1,mid=8011)
    actor=Actor.new("Paldea: #{Q::LABELS.fetch(key)} [QA]",8,9)
    Q.run(world:@world,map:Map.new(mid,{3=>actor}),event:actor,id:3,key:key,
      player:@money,able:-> { @team },fight:->(key,name,team) { @battle<<[key,name,team]; outcome },
      heal:-> { @healed+=1 })
  end

  def test_three_double_battles_and_real_leader_with_retry
    assert_equal :wrong_owner,act(:reception,1,8009)
    assert_equal :wrong_phase,act(:ryme)
    assert_equal :registered,act(:reception)
    assert_equal :ready,act(:start)
    @team=1
    assert_equal :need_two,act(:tas)
    @team=2
    assert_equal :wrong_phase,act(:lani)
    assert_equal :lost_retry,act(:tas,2)
    assert_equal 10,@money.money
    assert_equal :won,act(:tas)
    assert_equal :won,act(:lani)
    @world=Marshal.load(Marshal.dump(@world))
    assert_equal :won,act(:sledge)
    assert_equal 4,@healed
    refute Q.badge?(@world)
    assert_equal :unfinished,act(:ryme,0)
    assert_equal :won,act(:ryme)
    assert_equal 24370,@money.money
    assert Q.badge?(@world)
    assert_equal [[:BANETTE,41],[:MIMIKYU,41],[:HOUNDSTONE,41],[:TOXTRICITY,42]],@battle.last[2].map { |r| r.take(2) }
    assert_equal :GHOST,@battle.last[2].last.last
    bag=Bag.new([{}],false)
    assert_equal :no_space,Q.reward(@world,bag,-> { true })
    bag.space=true
    assert_equal :granted,Q.reward(@world,bag,-> { true })
    assert_equal :already_claimed,Q.reward(@world,bag,-> { true })
  end

  def test_cheer_unique_per_knockout_and_fails_closed_outside_exact_battle
    enemy=Object.new
    foreign=Object.new
    fallen=Fellow.new(1,0,[])
    one=Fellow.new(0,90,[])
    two=Fellow.new(2,20,[])
    live_enemy=Fellow.new(3,70,[])
    round=BattleRecord.new([enemy],[one,fallen,two,live_enemy],[])
    other=BattleRecord.new([foreign],[one,fallen,two,live_enemy],[])
    assert_raises(IOError) do
      Q.with_crowd(Struct.new(:party).new([enemy])) do
        Q.cheer(other,fallen,foreign)
        Q.cheer(round,fallen,enemy)
        Q.cheer(round,fallen,enemy)
        assert_equal [[:ATTACK,1]],one.raised
        assert_equal [[:ATTACK,1]],two.raised
        assert_empty live_enemy.raised
        assert_equal 1,round.msgs.length
        assert_empty other.msgs
        raise IOError
      end
    end
    Q.cheer(round,fallen,foreign)
    assert_equal 1,round.msgs.length
  end
end
