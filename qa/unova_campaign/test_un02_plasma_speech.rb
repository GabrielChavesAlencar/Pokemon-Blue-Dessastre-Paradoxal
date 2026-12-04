require "minitest/autorun"
require_relative "un02_bianca_scene"
require_relative "un02_juniper_lab"
require_relative "un02_town_map"
require_relative "un02_route1_group"
require_relative "un02_capture_reward"
require_relative "un02_accumula_center"
require_relative "un02_plasma_speech"
class PlasmaSpeechTest < Minitest::Test
  S=BlueUnovaPlasmaSpeech
  Map=Struct.new(:map_id)
  Walker=Struct.new(:x,:y)
  def setup
    $PokemonGlobal=Object.new
    @state={}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,@state)
    $PokemonGlobal.instance_variable_set(:@blue_unova_opening_qa,{"reported"=>true})
    $game_map=Map.new(4005)
    $game_player=Walker.new(18,16)
    $plasma_lines=[]
    $plasma_abort=false
  end
  def test_blocked_until_center
    refute S.play
    assert_empty $plasma_lines
    refute @state[S::DONE]
  end
  def test_requires_actual_plaza_cue
    @state[S::PREVIOUS]=true
    $game_map.map_id=4006
    refute S.play
    $game_map.map_id=4005
    $game_player.x=17
    refute S.play
    assert_empty $plasma_lines
  end
  def test_only_once_and_only_its_own_progress_after_reentry
    @state[S::PREVIOUS]=true
    assert S.play
    assert_equal S::LINES,$plasma_lines
    assert_equal [S::PREVIOUS,S::DONE].sort,@state.keys.sort
    $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
    refute S.play
    assert_equal({"reported"=>true},$PokemonGlobal.instance_variable_get(:@blue_unova_opening_qa))
  end
  def test_interruption_does_not_finish
    @state[S::PREVIOUS]=true
    $plasma_abort=true
    assert_raises(RuntimeError) { S.play }
    refute @state[S::DONE]
    $plasma_abort=false
    assert S.play
  end
end
def pbMessage(line)
  raise "interrupted speech" if $plasma_abort
  $plasma_lines << line
end
