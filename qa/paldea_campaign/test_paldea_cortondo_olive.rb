require "minitest/autorun"

module PaldeaTreasureHunt
  module A
    STORE=:@paldea_test_state
    def self.current_state(g); g.instance_variable_get(STORE)||{}; end
  end
  module F
    def self.owner?(map,event,id,name)
      id.is_a?(Integer) && event && map.events[id].equal?(event) && event.name==name
    end
  end
  def self.briefed?(g); g.instance_variable_get(:@briefed)==true; end
end

require_relative "paldea_cortondo_olive"

class TestCortondoOlive < Minitest::Test
  O=PaldeaCortondoOlive
  Event=Struct.new(:name,:x,:y)
  Map=Struct.new(:map_id,:events)
  Player=Struct.new(:x,:y,:direction)
  def setup
    @world=Object.new
    @world.instance_variable_set(:@briefed,true)
    @desk=Event.new(O::TABLE["desk"],90,11)
    @staff=Event.new(O::TABLE["attendant"],40,9)
    @olive=Event.new(O::TABLE["olive"],*O::START)
    @map=Map.new(O::MAP,{4=>@desk,5=>@staff,6=>@olive})
    @step=->(e,d) { dx,dy=O::D.fetch(d); e.x+=dx; e.y+=dy }
  end

  def reg(player=Player.new(90,12,8),map=@map,id=4)
    O.register(global:@world,map:map,event:@desk,id:id,player:player)
  end
  def start
    O.begin_or_resume(global:@world,map:@map,event:@staff,id:5,player:Player.new(40,10,8))
  end
  def push(d,legal:true,step:@step)
    dx,dy=O::D.fetch(d)
    p=Player.new(@olive.x-dx,@olive.y-dy,d)
    O.push(global:@world,map:@map,event:@olive,id:6,player:p,legal:->(*_) { legal },step:step)
  end
  def test_exact_event_and_briefing
    assert_equal :wrong_owner,reg(Player.new(90,12,2))
    assert_equal :wrong_owner,reg(Player.new(90,12,8),Map.new(8004,@map.events))
    assert_equal :wrong_owner,reg(Player.new(90,12,8),@map,5)
    assert_equal :desk_required,start
    @world.instance_variable_set(:@briefed,false)
    assert_equal :briefing_required,reg
    assert_nil O.state(@world)
    refute O.passed?(@world)
  end
  def test_only_physical_one_step_and_resume
    assert_equal :registered,reg
    assert_equal :already_registered,reg
    assert_equal :started,start
    assert_equal :blocked,push(6,legal:false)
    assert_equal :blocked,push(6,step:->(*_) {})
    assert_equal O::START,O.state(@world)["xy"]
    assert_equal :pushed,push(6)
    @world=Marshal.load(Marshal.dump(@world))
    assert_equal :resume,start
    assert_equal [42,13],O.state(@world)["xy"]
    @olive.x+=1
    assert_equal :stale_position,push(6)
    refute O.passed?(@world)
  end
  def test_goal_commits_once_without_a_badge
    assert_equal :registered,reg
    assert_equal :started,start
    12.times { assert_equal :pushed,push(6) }
    assert_equal :passed,push(2)
    assert_equal :not_active,push(6)
    assert_equal :finished,start
    assert O.passed?(Marshal.load(Marshal.dump(@world)))
    assert_equal [O::KEY],O::A.current_state(@world).keys
  end
end
