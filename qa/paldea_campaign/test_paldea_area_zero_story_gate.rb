require "minitest/autorun"
module PaldeaTreasureHunt
  module A
    def self.current_state(state); state; end
  end
  def self.briefed?(state); state[:brief]==true; end
end

require_relative "paldea_area_zero_story_gate"

class AreaZeroStoryGateTest < Minitest::Test
  G=PaldeaAreaZeroStoryGate

  def test_all_three_arc_finales_and_briefing_are_required
    keys=G::ARCS.values
    16.times do |mask|
      state={brief:mask[3]==1}
      keys.each_with_index { |key,i| state[key]=mask[i]==1 }
      assert_equal(mask==15,G.available?(state))
      assert_equal(mask==15,G.station_allowed?(state,1))
      refute G.lab_allowed?(state)
    end
  end

  def test_station_order_and_both_editions
    initial=G::ARCS.values.to_h { |key| [key,true] }.merge(brief:true)
    state=initial.dup
    [0,5,-1,"1",nil].each { |invalid| refute G.station_allowed?(state,invalid) }
    G::STATIONS.each_with_index do |station,i|
      assert G.station_allowed?(state,i+1)
      refute G.station_allowed?(state,i+2) if i<3
      refute G.lab_allowed?(state)
      state[station]=true
    end
    assert G.lab_allowed?(state)
    [:Scarlet,:Violet].each do |edition|
      own=G::TEAM.fetch(edition)
      other=G::TEAM.fetch(edition==:Scarlet ? :Violet : :Scarlet)
      assert G.guardian_allowed?(state.merge(G::AI_CLEARED=>own[:professor]),edition)
      refute G.guardian_allowed?(state.merge(G::AI_CLEARED=>other[:professor]),edition)
      refute G.credits_allowed?(state.merge(G::AI_CLEARED=>own[:professor],
        G::PROTOCOL_CLEARED=>other[:guardian]),edition)
      assert G.credits_allowed?(state.merge(G::AI_CLEARED=>own[:professor],
        G::PROTOCOL_CLEARED=>own[:guardian]),edition)
    end
    refute G.credits_allowed?(state,:Other)
    refute state.key?("paldea.story.base.ending.v1")
    refute initial.keys.any? { |key| G::STATIONS.include?(key) }
  end
end
