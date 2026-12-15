require "minitest/autorun"
module PaldeaKlawfTrial; end
module PaldeaOpeningArven; TYPE=:PALDEA_QA_ARVEN; end
require_relative "paldea_klawf_native"

class TestKlawfNativeProfile < Minitest::Test
  N=PaldeaKlawfNative
  class Specimen < Struct.new(:species,:hp,:totalhp)
    def types; [:BUG,:ROCK]; end
    prepend N::RockTitan
  end
  class Decision
    attr_reader :decision
    def initialize(specimen); @enemy=specimen; @decision=0; end
    def pbParty(_); [@enemy]; end
    def pbJudge; @decision=1 if @enemy.hp<=0; end
    prepend N::CliffRetreat
  end
  def test_type_and_retreat_only_for_owned_titan_and_positive_hp_under_limit
    own=Specimen.new(:KLAWF,10,100)
    ordinary=Specimen.new(:KLAWF,1,100)
    assert_raises(ArgumentError) { N.mark_titan(Specimen.new(:GEODUDE,1,100)) }
    N.mark_titan(own)
    assert_equal [:ROCK], own.types
    assert_equal [:BUG,:ROCK], ordinary.types
    N.stub(:retreating?,true) do
      d=Decision.new(ordinary); d.pbJudge; assert_equal 0,d.decision
      own.hp=11
      d=Decision.new(own); d.pbJudge; assert_equal 0,d.decision
      own.hp=10
      d=Decision.new(own); d.pbJudge; assert_equal 1,d.decision
      assert_equal 10,own.hp
    end
    N.stub(:retreating?,false) do
      d=Decision.new(own); d.pbJudge; assert_equal 0,d.decision
      own.hp=0
      d=Decision.new(own); d.pbJudge; assert_equal 1,d.decision
    end
  end
end
