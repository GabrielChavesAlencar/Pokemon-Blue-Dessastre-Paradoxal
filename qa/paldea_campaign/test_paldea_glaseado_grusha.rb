require_relative "test_paldea_kofu_quest"
require_relative "paldea_gym_battle_kit"
require_relative "paldea_glaseado_grusha"

class TestGlaseado < Minitest::Test
  Q=PaldeaGlaseado
  Map=Struct.new(:map_id,:events)
  Actor=Struct.new(:name,:x,:y)
  Player=Struct.new(:money)
  Bag=Struct.new(:pockets,:space) do
    def can_add?(*); space; end
    def quantity(k); pockets[0].fetch(k,0); end
    def add_all(k,n); pockets[0][k]=quantity(k)+n; true; end
  end
  def setup
    @browser=Object.new
    @browser.instance_variable_set(:@briefed,true)
    @wallet=Player.new(10)
    @bag=Bag.new([{}],false)
    @battles=0
    @rescues=0
    Q.clear_course
  end

  def record(role,mid)
    actor=Actor.new("Paldea: #{role.is_a?(Integer) ? "Snow Slope checkpoint #{role}" : Q::LABELS.fetch(role)} [QA]",4,7)
    [Map.new(mid,{3=>actor}),actor]
  end

  def stage(role,time=100,mid=(role==:clerk ? 8041 : 8040))
    map,event=record(role,mid)
    Q.course(world:@browser,map:map,event:event,id:3,role:role,now:time)
  end

  def grusha(outcome)
    map,event=record(:leader,8040)
    Q.match(world:@browser,map:map,event:event,id:3,player:@wallet,
      ready:-> { true },battle:->(team) { @battles+=1; assert_equal :ICE,team.last.last; outcome },
      heal:-> { @rescues+=1 },bag:@bag,compatible:-> { true })
  end

  def test_clock_course_identity_retry_and_badge
    assert_equal :course_required,grusha(1)
    assert_equal :registration_required,stage(:start)
    assert_equal :wrong_owner,stage(:clerk,100,8005)
    assert_equal :registered,stage(:clerk)
    assert_equal :clock_fault,stage(:start,Float::INFINITY)
    assert_equal :started,stage(:start)
    assert_equal :wrong_gate,stage(4,109)
    assert_equal :checkpoint,stage(1,110)
    assert_equal :missing_flags,stage(:finish,111)
    assert_equal :time_up,stage(2,190.01)
    assert_equal :not_started,stage(2,191)
    assert_equal :started,stage(:start,200)
    Q.clear_course
    assert_equal :not_started,stage(1,201)
    assert_equal :started,stage(:start,200)
    @browser=Marshal.load(Marshal.dump(@browser))
    assert_equal :not_started,stage(1,201)
    assert_equal :started,stage(:start,210)
    1.upto(6) { |n| assert_equal :checkpoint,stage(n,210+5*n) }
    assert_equal :passed,stage(:finish,300)
    assert_equal :lost_retry,grusha(2)
    assert_equal 10,@wallet.money
    assert_equal 1,@rescues
    assert_equal :bag_full,grusha(1)
    assert_equal 8650,@wallet.money
    @bag.space=true
    assert_equal :granted,grusha(1)
    assert_equal :already_claimed,grusha(1)
    assert_equal 2,@battles
    assert_equal 1,@bag.quantity(Q::MACHINE)
    assert Q.badge?(@browser)
  end
end
