require "minitest/autorun"
require_relative "un02_bianca_scene"
require_relative "un02_juniper_lab"
require_relative "un02_town_map"
require_relative "un02_route1_group"
require_relative "un02_capture_reward"
class CaptureRewardTest < Minitest::Test
  C=BlueUnovaCaptureTutorial
  Loc=Struct.new(:map_id)
  Player=Struct.new(:x,:y,:direction)
  class Bag
    attr_accessor :full
    def initialize; @balls=5; @full=false; end
    def quantity(item); item==:POKEBALL ? @balls : 0; end
    def can_add?(item,n); !full && item==:POKEBALL && n==5; end
    def add(item,n); return false unless can_add?(item,n); @balls+=n; true; end
  end
  def setup
    $PokemonGlobal=Object.new
    @state={}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,@state)
    $PokemonGlobal.instance_variable_set(:@blue_unova_opening_qa,{"reported"=>true})
    $game_map=Loc.new(4004)
    $game_player=Player.new(10,16,8)
    $bag=Bag.new
    $capture_lines=[]
  end
  def prereqs; @state[C::GROUP]=true; @state[C::PROOF]=true; end
  def test_canal_and_group_cannot_grant_without_demo
    refute C.play
    @state[C::GROUP]=true
    refute C.play
    assert_equal 5,$bag.quantity(:POKEBALL)
    assert_empty $capture_lines
  end
  def test_demo_alone_cannot_replace_group
    @state[C::PROOF]=true
    refute C.play
    assert_equal 5,$bag.quantity(:POKEBALL)
  end
  def test_wrong_map_cannot_grant
    prereqs
    $game_map.map_id=4002
    refute C.play
    assert_equal 5,$bag.quantity(:POKEBALL)
  end
  def test_grants_five_once_preserving_previous_balls_and_canal
    prereqs
    assert C.play
    $PokemonGlobal,$bag=Marshal.load(Marshal.dump([$PokemonGlobal,$bag]))
    refute C.play
    assert_equal 10,$bag.quantity(:POKEBALL)
    assert_equal({"reported"=>true},$PokemonGlobal.instance_variable_get(:@blue_unova_opening_qa))
    assert_equal [C::MESSAGE],$capture_lines
  end
  def test_full_bag_stays_eligible
    prereqs
    $bag.full=true
    refute C.play
    refute @state[C::DONE]
    $bag.full=false
    assert C.play
    assert_equal 10,$bag.quantity(:POKEBALL)
  end
end
def pbMessage(line)
  $capture_lines << line
end
