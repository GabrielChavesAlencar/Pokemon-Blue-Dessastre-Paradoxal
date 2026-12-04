require "minitest/autorun"
require_relative "un02_bianca_scene"
require_relative "un02_juniper_lab"
class LabTest < Minitest::Test
  L=BlueUnovaJuniperLab
  Location=Struct.new(:map_id)
  Walker=Struct.new(:x,:y,:direction)
  class Trainer
    attr_reader :has_pokedex, :writes
    def initialize(has=false); @has_pokedex=has; @writes=0; end
    def has_pokedex=(value); @writes+=1; @has_pokedex=value; end
  end
  def setup
    $PokemonGlobal=Object.new
    @progress={}
    $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,@progress)
    $game_map=Location.new(4003)
    $game_player=Walker.new(11,6,8)
    $player=Trainer.new
    $lab_dialogues=[]
    $lab_interrupt=false
  end
  def test_lab_locked_before_bianca
    refute L.play
    refute $player.has_pokedex
    assert_empty $lab_dialogues
  end
  def test_wrong_map_and_wrong_direction_are_no_ops
    @progress[L::VISIT]=true
    $game_map.map_id=4002
    refute L.play
    $game_map.map_id=4003
    $game_player.direction=2
    refute L.play
    assert_equal 0,$player.writes
  end
  def test_unlock_once_and_preserve_through_marshal
    @progress[L::VISIT]=true
    assert L.play
    $PokemonGlobal,$player=Marshal.load(Marshal.dump([$PokemonGlobal,$player]))
    refute L.play
    assert $player.has_pokedex
    assert_equal 1,$player.writes
    assert_equal [L::MESSAGE],$lab_dialogues
  end
  def test_preexisting_pokedex_is_not_overwritten
    @progress[L::VISIT]=true
    $player=Trainer.new(true)
    assert L.play
    assert_equal 0,$player.writes
    assert @progress[L::DONE]
  end
  def test_interrupted_dialogue_grants_nothing_and_allows_retry
    @progress[L::VISIT]=true
    $lab_interrupt=true
    assert_raises(RuntimeError) { L.play }
    assert_equal 0,$player.writes
    refute @progress[L::DONE]
    $lab_interrupt=false
    assert L.play
    assert_equal 1,$player.writes
  end
end
def pbMessage(line)
  raise "cancelled dialogue" if $lab_interrupt
  $lab_dialogues << line
end
