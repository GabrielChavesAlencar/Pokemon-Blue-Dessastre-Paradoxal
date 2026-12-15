require_relative "../mapid_lab/paldea_a03_historical_first_partner"
require_relative "paldea_opening_starter"
require_relative "paldea_opening_intro"
require "minitest/autorun"
class IntroTest < Minitest::Test
  P=PaldeaOpeningIntro
  World=Struct.new(:map_id,:events)
  Event=Struct.new(:name)
  def setup
    @global=Object.new
    @calls=[]
    @maps=P::SPECS.transform_values {|row| World.new(row[0],{1=>Event.new(row[1])})}
  end
  def step(phase)
    m=@maps.fetch(phase)
    P.advance(global:@global,map:m,id:1,event:m.events[1],phase:phase,display:->(line) { @calls<<line })
  end
  def test_sequence_and_reload
    assert_equal :earlier_scene_required,step(:clavell)
    assert_equal :earlier_scene_required,step(:gear)
    assert_empty @calls
    assert_equal :done,step(:mom)
    assert_equal :already_done,step(:mom)
    @global=Marshal.load(Marshal.dump(@global))
    assert_equal :done,step(:gear)
    assert_equal :introduced,step(:clavell)
    assert_equal :already_done,step(:clavell)
    assert_equal [true,true,true],PaldeaOpeningStarter.current_state(@global).values_at("mom_met","gear_ready","intro")
    assert_equal 3,@calls.length
  end
  def test_unowned_event_never_marks_phase
    @maps[:mom].map_id=8000
    assert_equal :wrong_owner,step(:mom)
    assert_empty PaldeaOpeningStarter.current_state(@global)
    assert_empty @calls
  end
end
