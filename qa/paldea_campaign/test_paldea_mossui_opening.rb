require "minitest/autorun"

module PaldeaTreasureHunt
  module A
    STORE=:@ledger
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(map,event,id,label)
      event && map.events[id].equal?(event) && event.name==label
    end
  end
  def self.announced?(global); A.current_state(global)[:announced]==true; end
end

require_relative "paldea_expansion_gate"
require_relative "paldea_kitakami_visit"
require_relative "paldea_mossui_opening"

class MossuiOpeningTest < Minitest::Test
  M=PaldeaMossuiOpening
  G=PaldeaExpansionGate
  V=PaldeaKitakamiVisit
  Player=Struct.new(:x,:y)
  Map=Struct.new(:map_id,:events)
  Event=Struct.new(:name)

  def setup
    @global=Object.new
    @ledger={announced:true,retained:17}.freeze
    @global.instance_variable_set(M::A::STORE,@ledger)
    @actual=[]
  end

  def visit(ending=false)
    @global.instance_variable_set(M::A::STORE,@ledger.merge(V::STATE=>:sent_to_mossui,G::BASE_ENDING=>ending).freeze)
  end

  def act(result,**changes)
    e=Event.new(M::CARMINE)
    opts={global:@global,map:Map.new(8063,{11=>e}),event:e,id:11,player:Player.new(*M::STANCE)}
    M.challenge(**opts.merge(changes),battle:->(mode,party) { @actual << [mode,party]; result })
  end

  def test_win_before_credits_and_no_extra_rewards
    assert_equal :locked,act(1)
    visit
    assert_equal :wrong_owner,act(1,id:91)
    refute M.center_access?(@global)
    assert_equal [:won,728],act(1)
    assert_equal :before,@actual.first[0]
    assert_equal [12,12,13],@actual.first[1].map { |p| p[1] }
    assert_equal [:POOCHYENA,:VULPIX,:POLTCHAGEIST],@actual.first[1].map(&:first)
    @global=Marshal.load(Marshal.dump(@global))
    assert M.center_access?(@global)
    assert_equal :already_done,act(1)
    assert_equal 1,@actual.length
    assert_equal 17,M::A.current_state(@global)[:retained]
    refute G.kitakami_ending?(@global)
    refute G.blueberry_story?(@global)
  end

  def test_no_partial_battle_and_loss_after_credits
    visit(true)
    assert_equal :not_completed,act(nil)
    assert_equal :not_completed,act(5)
    refute M.center_access?(@global)
    assert_equal [:lost,0],act(2)
    assert_equal :after,@actual.last[0]
    assert_equal [60,60,60],@actual.last[1].map { |p| p[1] }
    assert_equal [:GIGADRAIN,:SHADOWBALL,:FOULPLAY,:STUNSPORE],@actual.last[1].last.last
    assert M.center_access?(@global)
    assert_equal :already_done,act(1)
    refute G.blueberry_story?(@global)
  end
end
