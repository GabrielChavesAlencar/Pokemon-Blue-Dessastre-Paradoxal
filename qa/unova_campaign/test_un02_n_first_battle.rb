require "minitest/autorun"
require_relative "un02_bianca_scene"
require_relative "un02_juniper_lab"
require_relative "un02_town_map"
require_relative "un02_route1_group"
require_relative "un02_capture_reward"
require_relative "un02_accumula_center"
require_relative "un02_plasma_speech"
require_relative "un02_n_first_battle"
class NFirstTest < Minitest::Test
  N=BlueUnovaFirstN
  Map=Struct.new(:map_id)
  Walker=Struct.new(:x,:y,:direction)
  Trainer=Struct.new(:able_pokemon_count)
  def setup
    $DEBUG=false
    $PokemonGlobal=Object.new
    @state={}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,@state)
    $game_map=Map.new(4005)
    $game_player=Walker.new(20,15,8)
    $player=Trainer.new(1)
    $n_calls=[]
    $n_outcomes=[]
    def N.battle_outcome
      $n_calls << :battle
      $n_outcomes.shift
    end
  end
  def test_requires_speech_and_able_team
    refute N.play
    @state[N::PREVIOUS]=true
    $player.able_pokemon_count=0
    refute N.play
    assert_empty $n_calls
  end
  def test_loss_draw_and_retry_win_then_no_repeat_across_reload
    @state[N::PREVIOUS]=true
    $n_outcomes.concat([2,5,1])
    refute N.play
    refute N.play
    refute @state[N::DONE]
    assert N.play
    assert_equal({N::PREVIOUS=>true,N::DONE=>true},@state)
    $PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
    refute N.play
    assert_equal 3,$n_calls.count(:battle)
  end
  def test_no_debug_or_wrong_tile
    @state[N::PREVIOUS]=true
    $game_player.x=19
    refute N.play
    $game_player.x=20
    $DEBUG=true
    refute N.play
    assert_empty $n_calls
  end
  def test_roster_contract
    assert_equal [:PURRLOIN,7,[:SCRATCH,:GROWL]], [N::SPECIES,N::LEVEL,N::MOVES]
  end
end
def pbMessage(*); end
