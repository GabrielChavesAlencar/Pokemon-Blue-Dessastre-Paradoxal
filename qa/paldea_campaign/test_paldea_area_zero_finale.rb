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
F=PaldeaAreaZeroFinale
G=PaldeaAreaZeroStoryGate
Actor=Struct.new(:name,:x,:y)
Map=Struct.new(:map_id,:events)
Player=Struct.new(:x,:y)
ROWS=%i[professor protocol farewell].each_with_index.map do |role,i|
  [role,i+101,"Paldea: Zero Lab #{role} [QA]",i+3,5]
end
F.bind!(ROWS)
Bridge=Struct.new(:result,:history) do
  def professor(*args); history << [:professor,*args]; result; end
  def protocol(*args); history << [:protocol,*args]; result; end
  def farewell(*args); history << [:farewell,*args]; result; end
end
class AreaZeroFinaleTest < Minitest::Test
  def setup
    @world=Object.new
    @bridge=Bridge.new(:won,[])
  end

  def primed
    @world.instance_variable_set(:@quest,
      (G::ARCS.values+G::STATIONS).to_h { |key| [key,true] }.merge(brief:true))
  end

  def call(role, edition=:Scarlet, offset=1, map_id=8056)
    _,id,name,x,y=ROWS.find { |r| r[0]==role }
    event=Actor.new(name,x,y)
    F.activate(world:@world,role:role,id:id,event:event,subject:Map.new(map_id,{id=>event}),
               player:Player.new(x+offset,y),edition:edition,bridge:@bridge)
  end

  def test_locked_outside_owned_lab_and_before_stations
    assert_equal :wrong_event, call(:professor,:Scarlet,1,8051)
    assert_equal :wrong_event, call(:professor,:Scarlet,2)
    assert_equal :locked, call(:professor)
    assert_empty @bridge.history
    primed
    assert_equal :locked, call(:protocol)
    assert_equal :locked, call(:farewell)
  end

  def test_genuine_dual_battle_then_physical_outro_required
    primed
    @bridge.result=:loss
    assert_equal :retry, call(:professor)
    assert_equal :locked, call(:protocol)
    @bridge.result=:won
    assert_equal :professor_won, call(:professor)
    assert_equal :ROARINGMOON,@bridge.history.last.last.last.first
    assert_equal :already_won, call(:professor)
    assert_equal :locked, call(:protocol,:Violet)
    assert_equal :protocol_won, call(:protocol)
    assert_equal [:protocol,:Scarlet,:KORAIDON,:ORICHALCUMPULSE,72,68],@bridge.history.last
    assert_equal :outro_ready, call(:farewell)
    refute G::A.current_state(@world)[F::ENDING]
    @bridge.result=:arrived
    assert_equal :outro_ready, call(:farewell)
    refute G::A.current_state(@world)[F::ENDING]
  end

  def test_violet_team_and_physical_branch
    primed
    assert_equal :professor_won, call(:professor,:Violet)
    assert_equal :IRONVALIANT,@bridge.history.last.last.last.first
    assert_equal 67,@bridge.history.last.last.last[1]
    assert_equal :protocol_won, call(:protocol,:Violet)
    assert_equal [:protocol,:Violet,:MIRAIDON,:HADRONENGINE,72,68],@bridge.history.last
  end
end
