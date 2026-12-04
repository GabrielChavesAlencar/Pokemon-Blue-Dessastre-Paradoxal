require "minitest/autorun"
require_relative "un02_bianca_scene"
require_relative "un02_juniper_lab"
require_relative "un02_town_map"
require_relative "un02_route1_group"
class Route1GroupTest < Minitest::Test
  G=BlueUnovaRouteGroup
  Map=Struct.new(:map_id)
  Walker=Struct.new(:x,:y)
  Bag=Struct.new(:map) do
    def has?(key); key==:TOWNMAP && map; end
  end
  def setup
    $PokemonGlobal=Object.new
    @progress={}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,@progress)
    $game_map=Map.new(4004)
    $game_player=Walker.new(5,18)
    $bag=Bag.new(false)
    $route1_lines=[]
    $route1_interrupt=false
  end
  def test_no_sync_without_town_map_flag_and_item
    $bag.map=true
    refute G.play
    $bag.map=false
    @progress[G::MOM]=true
    refute G.play
    assert_empty $route1_lines
  end
  def test_no_scene_off_cue
    $bag.map=true
    @progress[G::MOM]=true
    $game_player.y=17
    refute G.play
    $game_player.y=18
    $game_map.map_id=4002
    refute G.play
  end
  def test_once_after_return_and_reload
    $bag.map=true
    @progress[G::MOM]=true
    assert G.play
    assert @progress[G::DONE]
    $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
    refute G.play
    assert_equal G::LINES,$route1_lines
  end
  def test_interrupt_does_not_mark_completion
    $bag.map=true
    @progress[G::MOM]=true
    $route1_interrupt=true
    assert_raises(RuntimeError) { G.play }
    refute @progress[G::DONE]
    $route1_interrupt=false
    assert G.play
  end
end
def pbMessage(line)
  raise "cancelled dialogue" if $route1_interrupt
  $route1_lines << line
end
