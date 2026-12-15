# frozen_string_literal: true
require "minitest/autorun"
module PaldeaOpeningStarter
  STORE=:@story
  def self.current_state(global); global.instance_variable_get(STORE) || {}; end
end
module PaldeaOpeningFarewell
  def self.owner?(map,event,id,name); map.events[id].equal?(event) && event.name==name; end
end
module PaldeaOpeningCapture
  def self.finished?(global); PaldeaOpeningStarter.current_state(global)["tutorial"]==true; end
end
require_relative "paldea_opening_cove"
require_relative "paldea_cove_legendary_pair"
module PaldeaLeagueVictory
  def self.league_clear?(global); PaldeaOpeningStarter.current_state(global)["receipt.geeta"]==true; end
end
class TestPaldeaCoveLegendaryPair < Minitest::Test
  P=PaldeaCoveLegendaryPair
  V=PaldeaOpeningCove
  Map=Struct.new(:map_id,:events)
  Actor=Struct.new(:name,:x,:y)
  Position=Struct.new(:x,:y)
  def setup
    @global=Object.new
    @event=Actor.new(V::NAME,12,58)
    @map=Map.new(8028,{9=>@event})
    @calls=[]
  end
  def data(edition,clear=true)
    {V::VERSION=>edition,V::ACTOR=>V::VARIANTS.fetch(edition).to_s,V::FED=>true,
      "tutorial"=>true,"receipt.geeta"=>clear,"nemona_final"=>true,"swim"=>true,"climb"=>true}.freeze
  end
  def play(outcome:4,**args)
    P.run(**{global:@global,map:@map,event:@event,id:9,player:Position.new(11,58),
      accept:->(_){true},battle:->(species){ @calls<<species; outcome }}.merge(args))
  end
  def test_same_anchor_tradeoff_is_edition_independent_and_persistent
    { "scarlet"=>:MIRAIDON,"violet"=>:KORAIDON }.each do |edition,species|
      start=data(edition)
      @global.instance_variable_set(:@story,start)
      assert_equal :retry,play(outcome:2)
      assert_equal :retry,play(outcome:1)
      assert_equal start,@global.instance_variable_get(:@story)
      assert_equal :caught,play
      assert_equal [species]*3,@calls.last(3)
      @global=Marshal.load(Marshal.dump(@global))
      assert_equal :unavailable,play
      assert_equal start.merge(P::CAPTURE=>species.to_s),@global.instance_variable_get(:@story)
    end
  end
  def test_league_and_exact_map_actor_and_position_are_mandatory
    @global.instance_variable_set(:@story,data("scarlet",false))
    assert_equal :unavailable,play
    @global.instance_variable_set(:@story,data("scarlet"))
    assert_equal :wrong_anchor,play(map:Map.new(8056,{9=>@event}))
    assert_equal :wrong_anchor,play(event:@event.dup)
    assert_equal :wrong_anchor,play(player:Position.new(12,59))
    assert_equal :declined,play(accept:->(_){false})
    assert_empty @calls
    @global.instance_variable_set(:@story,{"receipt.geeta"=>true}.freeze)
    assert_equal :unavailable,play
  end
end
