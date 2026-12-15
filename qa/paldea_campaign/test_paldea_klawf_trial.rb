require "minitest/autorun"

module PaldeaTreasureHunt
  module A
    STORE=:@paldea_test_state
    def self.current_state(g); g.instance_variable_get(STORE)||{}; end
  end
  module F
    def self.owner?(map,event,id,name); map.events[id].equal?(event) && event.name==name; end
  end
  def self.briefed?(g); g.instance_variable_get(:@briefed)==true; end
end

require_relative "paldea_klawf_trial"

class TestKlawfTrial < Minitest::Test
  K=PaldeaKlawfTrial
  Event=Struct.new(:name)
  Map=Struct.new(:map_id,:events)
  def setup
    @global=Object.new
    @global.instance_variable_set(:@briefed,true)
    @events=K::LABELS.values.map { |name| Event.new(name) }
    @map=Map.new(K::MAP,@events.each_with_index.to_h { |v,i| [i,v] })
    @traces=[]
    @heals=0
  end

  def call(step,result=1,edition=:Scarlet,fed:true,loc:@map)
    id=K::LABELS.keys.index(step)
    K.on_step(global:@global,map:loc,event:@events[id],id:id,step:step,edition:edition,
      battle:->(*args) { @traces<<args;result },
      feed:->(*args) { @traces<<args;fed },reset:-> { @heals+=1 })
  end

  def test_two_battles_then_correct_dragon_and_no_repeated_rewards
    assert_equal :earlier_phase_required,call(:chase)
    assert_equal :wrong_owner,call(:cliff,1,:Scarlet,loc:Map.new(8002,@map.events))
    assert_equal :wrong_edition,call(:cliff,1,:Invalid)
    assert_equal :lost_retry,call(:cliff,2)
    assert_equal :pursuit,call(:cliff)
    assert_equal :already_done,call(:cliff)
    refute K.herba_access?(@global)
    assert_equal :lost_retry,call(:chase,2)
    assert_equal :herba_room,call(:chase)
    assert_equal 2,@heals
    @global=Marshal.load(Marshal.dump(@global))
    assert K.herba_access?(@global)
    refute K.dash_unlocked?(@global)
    assert_equal :not_fed,call(:meal,1,:Scarlet,fed:false)
    refute K.dash_unlocked?(@global)
    assert_equal :dash_unlocked,call(:meal)
    assert_equal :already_done,call(:meal)
    assert K.dash_unlocked?(@global)
    assert_equal [K::KEY],K::A.current_state(@global).keys
    assert_equal [[:cliff,:KLAWF,nil],[:cliff,:KLAWF,nil],[:chase,:KLAWF,:ARVEN],
                  [:chase,:KLAWF,:ARVEN],[:KORAIDON,:SWEET_HERBA_MYSTICA],[:KORAIDON,:SWEET_HERBA_MYSTICA]],@traces
  end

  def test_violet_partner_and_briefing_guard
    @global.instance_variable_set(:@briefed,false)
    assert_equal :briefing_required,call(:cliff,1,:Violet)
    @global.instance_variable_set(:@briefed,true)
    [:cliff,:chase,:meal].each { |phase| call(phase,1,:Violet) }
    assert_equal [:MIRAIDON,:SWEET_HERBA_MYSTICA],@traces.last
  end
end
