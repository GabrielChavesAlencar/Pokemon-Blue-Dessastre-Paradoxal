require_relative "../mapid_lab/paldea_a03_historical_first_partner"
require_relative "paldea_opening_starter"
require_relative "paldea_opening_beach_battle"
require "minitest/autorun"
class BeachTest < Minitest::Test
  B=PaldeaOpeningBeachBattle
  A=PaldeaOpeningStarter
  Event=Struct.new(:name)
  Map=Struct.new(:map_id,:events)
  Player=Struct.new(:money)
  def setup
    @world=Object.new
    @actor=Event.new(B::NAME)
    @map=Map.new(8000,{5=>@actor})
    @player=Player.new(1000)
    @calls=[]
  end
  def choose(s)
    @world.instance_variable_set(A::STORE,{"intro"=>true,A::Fact::KEY=>{
     "schema"=>A::Fact::SCHEMA,"species"=>s,"origin"=>A::Fact::OWNER,"map"=>A::Fact::MAP}})
  end
  def play(decision,dex=true)
    B.run(global:@world,player:@player,map:@map,event:@actor,id:5,
      battle: ->(*team) { @calls<<team; decision },
      dex: ->(_) { @calls<<:dex; dex },heal: ->(_) { @calls<<:heal })
  end
  def test_three_rosters_and_outcomes
    expected={
      "SPRIGATITO"=>[:QUAXLY,:TORRENT,[:POUND,:GROWL,:WATERGUN]],
      "FUECOCO"=>[:SPRIGATITO,:OVERGROW,[:SCRATCH,:TAILWHIP,:LEAFAGE]],
      "QUAXLY"=>[:FUECOCO,:BLAZE,[:TACKLE,:LEER,:EMBER]],
    }
    expected.each do |hero,foe|
      [1,2].each do |decision|
        setup
        choose(hero)
        assert_equal(decision==1 ? :won : :lost,play(decision))
        assert_equal [foe,:heal,:dex],@calls
        assert_equal(decision==1 ? 1300 : 1000,@player.money)
        assert_equal true,A.current_state(@world)["nemona_beach_dex"]
        @world=Marshal.load(Marshal.dump(@world))
        assert_equal :already_finished,play(1)
        assert_equal 3,@calls.size
      end
    end
  end
  def test_cancel_and_unowned_never_progress
    assert_equal :starter_required,play(1)
    assert_empty @calls
    choose("QUAXLY")
    @map.map_id=8028
    assert_equal :wrong_owner,play(1)
    assert_empty @calls
    @map.map_id=8000
    assert_equal :unfinished,play(0)
    assert_equal 1000,@player.money
    assert_nil A.current_state(@world)["nemona_beach_result"]
  end
  def test_no_replayed_battle_or_money_when_dex_handoff_retries
    choose("FUECOCO")
    assert_equal :pending_dex,play(1,false)
    assert_equal "win",A.current_state(@world)["nemona_beach_result"]
    assert_equal 1300,@player.money
    refute A.current_state(@world)["nemona_beach_dex"]
    @world=Marshal.load(Marshal.dump(@world))
    assert_equal :dex_recovered,play(2,true)
    assert_equal true,A.current_state(@world)["nemona_beach_dex"]
    assert_equal 1300,@player.money
    assert_equal 1,@calls.count {|x| x.is_a?(Array) }
  end
end
