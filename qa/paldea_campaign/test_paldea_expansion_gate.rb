require "minitest/autorun"
module PaldeaTreasureHunt
  module A
    def self.current_state(g); g; end
  end
  def self.announced?(g); g[:hunt_announced]==true; end
end
require_relative "paldea_expansion_gate"

class TestExpansionProgress < Minitest::Test
  G=PaldeaExpansionGate
  def test_all_gate_combinations_and_no_mutation
    [false,true].repeated_permutation(4) do |hunt,base,teal,blue|
      save={hunt_announced:hunt,G::BASE_ENDING=>base,G::TEAL_MASK_ENDING=>teal,G::BLUEBERRY_ENDING=>blue}.freeze
      snapshot=Marshal.dump(save)
      assert_equal hunt,G.kitakami_story?(save)
      assert_equal hunt && base,G.base_ending?(save)
      assert_equal hunt && teal,G.kitakami_ending?(save)
      assert_equal hunt && base && teal,G.blueberry_story?(save)
      assert_equal hunt && base && teal && blue,G.blueberry_ending?(save)
      assert_equal snapshot,Marshal.dump(save)
    end
  end

  def test_untrusted_truthy_milestones_are_not_completion
    save={hunt_announced:true,G::BASE_ENDING=>:preview,G::TEAL_MASK_ENDING=>1}
    assert G.kitakami_story?(save)
    refute G.blueberry_story?(save)
    refute G.blueberry_ending?({})
    refute G.kitakami_story?({hunt_announced:"true"})
  end
end
