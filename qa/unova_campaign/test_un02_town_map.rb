require "minitest/autorun"
require_relative "un02_bianca_scene"
require_relative "un02_juniper_lab"
require_relative "un02_town_map"
class TownMapTest < Minitest::Test
  T=BlueUnovaTownMap
  Loc=Struct.new(:map_id)
  Walker=Struct.new(:x,:y,:direction)
  class Bag
    attr_reader :count, :adds
    attr_accessor :full
    def initialize(count=0); @count=count; @adds=0; @full=false; end
    def has?(item); item==:TOWNMAP && @count>0; end
    def can_add?(item,n); !full && item==:TOWNMAP && n==1; end
    def add(item,n)
      return false unless can_add?(item,n)
      @count+=n; @adds+=1; true
    end
  end
  def setup
    $PokemonGlobal=Object.new
    @state={}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,@state)
    $game_map=Loc.new(4002)
    $game_player=Walker.new(24,11,8)
    $bag=Bag.new
    $tm_lines=[]
  end
  def test_before_pokedex
    refute T.play
    assert_equal 0,$bag.count
    assert_empty $tm_lines
  end
  def test_wrong_map_tile_or_facing
    @state[T::LAB]=true
    $game_map.map_id=4003
    refute T.play
    $game_map.map_id=4002
    $game_player.y=10
    refute T.play
    $game_player.y=11
    $game_player.direction=2
    refute T.play
    assert_equal 0,$bag.count
  end
  def test_once_after_serializing_progress_and_bag
    @state[T::LAB]=true
    assert T.play
    $PokemonGlobal,$bag=Marshal.load(Marshal.dump([$PokemonGlobal,$bag]))
    refute T.play
    assert_equal 1,$bag.count
    assert_equal 1,$bag.adds
    assert_equal [T::MESSAGE],$tm_lines
  end
  def test_preexisting_item_does_not_duplicate
    @state[T::LAB]=true
    $bag=Bag.new(1)
    assert T.play
    assert_equal 1,$bag.count
    assert_equal 0,$bag.adds
    assert @state[T::DONE]
  end
  def test_bag_failure_can_retry
    @state[T::LAB]=true
    $bag.full=true
    refute T.play
    refute @state[T::DONE]
    assert_empty $tm_lines
    $bag.full=false
    assert T.play
    assert_equal 1,$bag.count
  end
end
def pbMessage(line)
  $tm_lines << line
end
