require_relative "test_paldea_kofu_quest" # Provides shared Treasure Hunt fixture only.
require_relative "paldea_artazon_sunflora"

class TestArtazonSunflora < Minitest::Test
  S=PaldeaArtazonSunflora
  Actor=Struct.new(:name,:x,:y)
  Map=Struct.new(:map_id,:events)
  Hero=Struct.new(:x,:y,:direction)

  def setup
    @world=Object.new
    @world.instance_variable_set(:@briefed,true)
    @reset=0
    @fights=0
  end

  def call(step,answer=1,facing:8,owner:8004)
    label=step==:desk ? S::DESK : S::LABELS[step]
    actor=Actor.new(label,2,3)
    S.interact(world:@world,map:Map.new(owner,{1=>actor}),event:actor,id:1,
               hero:Hero.new(2,4,facing),step:step,battle:-> { @fights+=1; answer },
               reset:-> { @reset+=1 })
  end

  def test_collect_ten_after_registration_and_persist
    assert_equal :registration_required,call(3)
    assert_equal :wrong_owner,call(:desk,1,owner:8014)
    assert_equal :registered,call(:desk)
    assert_equal :lost_retry,call(3,2)
    assert_equal [@reset,@fights],[1,1]
    assert_equal :unfinished,call(7,0)
    assert_empty S.state(@world)[:found]
    assert_equal :wrong_owner,call(1,1,facing:2)
    (1..9).reverse_each { |n| assert_equal :found,call(n) }
    assert_equal :already_found,call(3)
    assert_equal :continue_search,call(:desk)
    refute S.complete?(@world)
    @world=Marshal.load(Marshal.dump(@world))
    assert_equal :found,call(10)
    assert_equal :complete,call(:desk)
    assert_equal :already_complete,call(:desk)
    assert_equal 5,@fights
    assert S.complete?(@world)
    assert_equal [S::KEY],S::A.current_state(@world).keys
  end
end
