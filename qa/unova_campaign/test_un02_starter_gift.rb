require "minitest/autorun"
require_relative "un02_bianca_scene"
require_relative "un02_starter_gift"
module GameData
  Species=Class.new do
    def self.get(value); Struct.new(:name).new(value.to_s); end
  end
end
Pokemon=Struct.new(:species,:level)
class StarterGiftTest < Minitest::Test
  G=BlueUnovaStarterGift
  Loc=Struct.new(:map_id)
  Walker=Struct.new(:x,:y,:direction)
  Trainer=Struct.new(:party) do
    def party_full?; party.length>=6; end
  end
  def setup
    $PokemonGlobal=Object.new
    $game_map=Loc.new(4000)
    $game_player=Walker.new(8,6,8)
    $player=Trainer.new([])
    $choice=3
    $prompts=0
    $grant_fail=false
  end
  def test_all_three_choices_are_unique_and_stored
    G::OPTIONS.each_with_index do |species,i|
      setup
      $choice=i
      assert G.play
      $PokemonGlobal,$player=Marshal.load(Marshal.dump([$PokemonGlobal,$player]))
      refute G.play
      assert_equal [[species,5]],$player.party.map { |m| [m.species,m.level] }
      assert_equal({G::DONE=>true,G::SPECIES_KEY=>species.to_s},BlueUnovaBiancaScene.progress)
      assert_equal 1,$prompts
    end
  end
  def test_cancel_no_pokemon_or_progress
    refute G.play
    assert_empty $player.party
    assert_nil BlueUnovaBiancaScene.progress
  end
  def test_full_party_does_not_open_menu_or_use_box
    $player.party.concat(Array.new(6){Pokemon.new(:PATRAT,2)})
    refute G.play
    assert_equal 0,$prompts
    assert_equal 6,$player.party.length
    assert_nil BlueUnovaBiancaScene.progress
  end
  def test_failed_native_grant_can_retry
    $choice=1
    $grant_fail=true
    refute G.play
    assert_nil BlueUnovaBiancaScene.progress
    $grant_fail=false
    assert G.play
  end
end
def pbMessage(*)
  $prompts+=1
  $choice
end
def pbAddPokemonSilent(pokemon,*)
  return false if $grant_fail
  $player.party << pokemon
  true
end
