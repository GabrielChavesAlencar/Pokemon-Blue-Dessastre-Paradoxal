# frozen_string_literal: true
require "minitest/autorun"
module PaldeaTreasureHunt
  module A
    STORE=:@quest
    def self.current_state(world); world.instance_variable_get(STORE) || {}; end
  end
  def self.briefed?(world); A.current_state(world)[:brief]==true; end
end
require_relative "paldea_area_zero_story_gate"
require_relative "paldea_area_zero_finale"
require_relative "paldea_area_zero_return"
F=PaldeaAreaZeroFinale
G=PaldeaAreaZeroStoryGate
R=PaldeaAreaZeroReturn
F.bind!([[:professor,1,"Paldea: Zero Lab professor [QA]",5,5],
         [:protocol,2,"Paldea: Zero Lab protocol [QA]",6,5],
         [:farewell,3,"Paldea: Zero Lab farewell [QA]",7,5]])
R.bind_arrival!([8002,42,"Paldea: The Way Home arrival [QA]",49,70])
Actor=Struct.new(:name,:x,:y)
Map=Struct.new(:map_id,:events)
Point=Struct.new(:x,:y)
class ReturnTest < Minitest::Test
  def setup
    @world=Object.new
    @world.instance_variable_set(:@quest,(G::ARCS.values+G::STATIONS).to_h { |k| [k,true] }
      .merge(brief:true,G::AI_CLEARED=>:SADA,G::PROTOCOL_CLEARED=>:KORAIDON))
    @lab=Actor.new("Paldea: Zero Lab farewell [QA]",7,5)
    @home=Actor.new("Paldea: The Way Home arrival [QA]",49,70)
  end

  def ask
    R.begin_return(world:@world,id:3,event:@lab,lab:Map.new(8056,{3=>@lab}),player:Point.new(7,6),edition: :Scarlet)
  end

  def finish(x=49,y=69,map=8002,edition=:Scarlet,&credits)
    R.finish(world:@world,id:42,event:@home,map:Map.new(map,{42=>@home}),player:Point.new(x,y),
      edition:edition,roll_credits:credits)
  end

  def test_verified_return_and_completed_credits_once
    u=->(*_) { flunk("credits called before return was earned") }
    assert_equal :locked,finish(&u)
    assert_equal :ready,ask
    assert_equal :ready,ask
    assert_equal :wrong_arrival,finish(47,70,&u)
    assert_equal :wrong_arrival,finish(49,69,8056,&u)
    assert_equal :locked,finish(49,69,8002,:Violet,&u)
    assert_equal :retry,finish { :interrupted }
    refute G::A.current_state(@world)[F::ENDING]
    assert_equal :ended,finish { :complete }
    assert G::A.current_state(@world)[F::ENDING]
    refute G::A.current_state(@world).key?(R::PENDING)
    assert_equal :ended,finish(&u)
  end
end
