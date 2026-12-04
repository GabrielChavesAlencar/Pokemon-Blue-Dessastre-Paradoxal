require "minitest/autorun"
require_relative "un02_bianca_scene"

Loc = Struct.new(:map_id)
Player = Struct.new(:x,:y)
def pbMessage(line)
  $unova_bianca_messages << line
  raise "cancelled dialogue" if $unova_bianca_fail
  BlueUnovaBiancaScene.play if $unova_bianca_reenter
end

class BiancaSceneTest < Minitest::Test
  S = BlueUnovaBiancaScene
  def setup
    $PokemonGlobal=Object.new
    $game_map=Loc.new(4078)
    $game_player=Player.new(7,5)
    $unova_bianca_messages=[]
    $unova_bianca_fail=false
    $unova_bianca_reenter=false
    @progress={}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,@progress)
  end

  def eligible
    @progress[S::PREVIOUS]=true
  end

  def test_before_mom_no_dialogue_or_progress
    refute S.play
    assert_empty $unova_bianca_messages
    refute S.completed?
  end

  def test_wrong_map_or_tile_cannot_finish
    eligible
    $game_map.map_id=4002
    refute S.play
    $game_map.map_id=4078
    $game_player.y=9
    refute S.play
    assert_empty $unova_bianca_messages
  end

  def test_exactly_once_after_return_and_serialization
    eligible
    assert S.play
    assert S.completed?
    assert_equal S::LINES,$unova_bianca_messages
    assert_equal({S::PREVIOUS=>true,S::VISIT=>true},@progress)
    $game_map.map_id=4002
    refute S.play
    $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
    $game_map.map_id=4078
    refute S.play
    assert_equal 3,$unova_bianca_messages.length
  end

  def test_interrupted_scene_does_not_mark_progress_and_can_retry
    eligible
    $unova_bianca_fail=true
    assert_raises(RuntimeError){ S.play }
    refute S.completed?
    $unova_bianca_fail=false
    $unova_bianca_messages.clear
    assert S.play
    assert_equal 3,$unova_bianca_messages.length
  end

  def test_event_not_reentrant
    eligible
    $unova_bianca_reenter=true
    assert S.play
    assert_equal 3,$unova_bianca_messages.length
  end
end
