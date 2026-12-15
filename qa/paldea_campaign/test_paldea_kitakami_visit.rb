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
  def self.announced?(global)
    A.current_state(global)[:announced]==true
  end
end

require_relative "paldea_expansion_gate"
require_relative "paldea_kitakami_visit"

class KitakamiVisitTest < Minitest::Test
  V=PaldeaKitakamiVisit
  E=PaldeaExpansionGate
  Player=Struct.new(:x,:y)
  Map=Struct.new(:map_id,:events)
  Event=Struct.new(:name)

  def setup
    @global=Object.new
    @global.instance_variable_set(V::A::STORE,{untouched:39}.freeze)
    @seen=[]
  end

  def opts(key)
    mid,label,stance=V::LOCATIONS.fetch(key)
    event=Event.new(label)
    {global:@global,map:Map.new(mid,{89=>event}),event:event,id:89,player:Player.new(*stance)}
  end

  def step(key,choice=true,**overrides)
    V.step(key,**opts(key).merge(overrides),present:->(k) { @seen << k; choice })
  end

  def allowed(key,**overrides)
    V.road?(key,**opts(key).merge(overrides))
  end

  def announce
    @global.instance_variable_set(V::A::STORE,V::A.current_state(@global).merge(announced:true).freeze)
  end

  def test_invitation_then_destination_and_no_duplicate_or_ending
    refute allowed(:to_town)
    refute allowed(:to_road)
    assert_equal :locked,step(:invitation)
    assert_empty @seen
    announce
    assert_equal :no_trip,step(:briefing)
    assert_equal :postponed,step(:invitation,false)
    assert_nil V.phase(@global)
    assert_equal :recorded,step(:invitation)
    assert_equal :trip_accepted,V.phase(@global)
    assert_equal :trip_already_accepted,step(:invitation)
    refute allowed(:to_town)
    assert_equal :recorded,step(:briefing)
    @global=Marshal.load(Marshal.dump(@global))
    assert_equal :sent_to_mossui,V.phase(@global)
    assert allowed(:to_town)
    assert allowed(:to_road)
    assert_equal :already_briefed,step(:briefing)
    assert_equal [:invitation,:invitation,:briefing],@seen
    assert_equal 39,V::A.current_state(@global)[:untouched]
    refute E.base_ending?(@global)
    refute E.kitakami_ending?(@global)
    refute E.blueberry_story?(@global)
  end

  def test_owner_and_square_are_required_both_ways
    announce
    assert_equal :wrong_owner,step(:invitation,player:Player.new(0,0))
    assert_equal :wrong_owner,step(:invitation,id:7)
    assert_equal :wrong_owner,step(:invitation,map:Map.new(4002,{}))
    assert_equal :recorded,step(:invitation)
    assert_equal :recorded,step(:briefing)
    [:to_town,:to_road].each do |key|
      refute allowed(key,id:7)
      refute allowed(key,player:Player.new(0,0))
    end
  end
end
