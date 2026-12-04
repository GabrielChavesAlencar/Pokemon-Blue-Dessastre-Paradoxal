require "minitest/autorun"
require_relative "un02_bianca_scene"
require_relative "un02_juniper_lab"
require_relative "un02_town_map"
require_relative "un02_route1_group"
require_relative "un02_capture_reward"
require_relative "un02_accumula_center"
class AccumulaCenterTest < Minitest::Test
  C=BlueUnovaAccumulaCenter
  Map=Struct.new(:map_id)
  Walker=Struct.new(:x,:y,:direction)
  def setup
    $PokemonGlobal=Object.new
    @state={}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,@state)
    $PokemonGlobal.instance_variable_set(:@blue_unova_opening_qa,{"reading"=>true})
    $game_map=Map.new(4006)
    $game_player=Walker.new(8,8,8)
    $center_lines=[]
    $center_abort=false
  end
  def approve
    @state[C::DEMO]=true
    @state[C::TUTORIAL]=true
  end
  def test_no_tutorial_no_intro
    refute C.play
    @state[C::TUTORIAL]=true
    refute C.play
    @state.delete(C::TUTORIAL)
    @state[C::DEMO]=true
    refute C.play
    assert_empty $center_lines
  end
  def test_map_tile_direction_are_required
    approve
    $game_map.map_id=4005
    refute C.play
    $game_map.map_id=4006
    $game_player.x=7
    refute C.play
    $game_player.x=8
    $game_player.direction=2
    refute C.play
  end
  def test_once_across_memory_reload_and_keep_canal
    approve
    assert C.play
    assert_equal C::LINES,$center_lines
    assert_equal [C::DEMO,C::TUTORIAL,C::DONE].sort,@state.keys.sort
    $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
    refute C.play
    assert_equal({"reading"=>true},$PokemonGlobal.instance_variable_get(:@blue_unova_opening_qa))
  end
  def test_interruption_does_not_advance
    approve
    $center_abort=true
    assert_raises(RuntimeError) { C.play }
    refute @state[C::DONE]
    $center_abort=false
    assert C.play
  end
end
def pbMessage(line)
  raise "interrupted dialogue" if $center_abort
  $center_lines << line
end
