require_relative "test_paldea_opening_mesagoza_gate"
require_relative "paldea_opening_north_road"
class NorthApproachTest < Minitest::Test
  N=PaldeaOpeningNorthRoad
  G=PaldeaOpeningMesagozaGate
  def test_north_approach_not_the_same_as_admission
    t=FirstLosPlatosTest.new(:unused);t.setup
    g=t.instance_variable_get(:@state)
    N::LABELS.each do |mid,names|
      names.each do |name|
        npc=FarewellTest::Actor.new(name)
        map=FarewellTest::Map.new(mid,{3=>npc})
        refute N.ready?(g,map,npc,1)
        refute N.ready?(g,map,npc,3)
      end
    end
    assert_equal :visited,t.intro
    N::LABELS.each do |mid,names|
      names.each do |name|
        npc=FarewellTest::Actor.new(name)
        map=FarewellTest::Map.new(mid,{3=>npc})
        assert N.ready?(g,map,npc,3)
        refute G.gate_ready?(g,map,npc,3)
      end
    end
  end
end
