require_relative "../mapid_lab/paldea_a03_historical_first_partner"
require_relative "paldea_opening_starter"
require "minitest/autorun"
class StarterTest < Minitest::Test
  A=PaldeaOpeningStarter
  F=PaldeaFirstPartnerFact
  Actor=Struct.new(:name)
  Map=Struct.new(:map_id,:events)
  Player=Struct.new(:party)
  Pokemon=Struct.new(:species,:level)
  def setup
    @world=Object.new
    @player=Player.new([])
    @intro=Actor.new(A::EVENT_NAMES[:intro])
    @choice=Actor.new(A::EVENT_NAMES[:choice])
    @map=Map.new(8000,{2=>@intro,3=>@choice})
  end
  def introduce
    A.record_intro(global:@world,map:@map,event_id:2,event:@intro)
  end
  def choose(index,object: @choice,build: nil)
    A.select(global:@world,player:@player,map:@map,event_id:3,event:object,index:index,
      build: build || ->(s,l,_p) { Pokemon.new(s,l) })
  end
  def test_wrong_map_and_wrong_event_do_not_set_intro_or_award
    @map.map_id=8028
    assert_equal :wrong_owner,introduce
    assert_equal :wrong_owner,choose(0)
    @map.map_id=8000
    assert_equal :wrong_owner,choose(0,object: Actor.new(A::EVENT_NAMES[:choice]))
    assert_equal :intro_required,choose(0)
    assert_empty @player.party
  end
  def test_all_choices_persist_and_do_not_duplicate
    F::SPECIES.each_with_index do |species,i|
      setup
      assert_equal :introduced,introduce
      assert_equal :already_introduced,introduce
      assert_equal :granted,choose(i)
      assert_equal [[species.to_sym,5]],@player.party.map {|p| [p.species,p.level] }
      @world,@player=Marshal.load(Marshal.dump([@world,@player]))
      assert_equal species,F.fact_species(A.current_state(@world))
      assert_equal :already_chosen,choose((i+1)%3)
      assert_equal 1,@player.party.length
    end
  end
  def test_cancel_never_creates_pokemon_or_mutates_state
    introduce
    before=Marshal.dump([@world,@player])
    [nil,3,-1,"0"].each do |i|
      assert_equal :cancelled,choose(i,build: ->(*) { flunk "cancel called factory" })
      assert_equal before,Marshal.dump([@world,@player])
    end
  end
  def test_bad_grant_rolls_back_and_safe_retry_succeeds
    introduce
    before=Marshal.dump([@world,@player])
    assert_equal :grant_failed,choose(0,build: ->(*) { raise "missing species" })
    assert_equal :grant_failed,choose(0,build: ->(*) { Pokemon.new(:QUAXLY,8) })
    assert_equal before,Marshal.dump([@world,@player])
    assert_equal :granted,choose(0)
  end
  def test_nonempty_party_is_never_modified
    introduce
    @player.party << Pokemon.new(:PIKACHU,12)
    before=Marshal.dump([@world,@player])
    assert_equal :unexpected_party,choose(0)
    assert_equal before,Marshal.dump([@world,@player])
  end
  def test_failed_state_write_rolls_back_new_party_member
    introduce
    @world.freeze
    assert_equal :grant_failed,choose(0)
    assert_empty @player.party
    assert_nil F.fact_species(A.current_state(@world))
  end
  def test_recursive_award_attempt_is_denied
    introduce
    assert_equal :granted,choose(0,build: ->(s,l,_p) {
      assert_equal :busy,choose(1)
      Pokemon.new(s,l)
    })
    assert_equal [:SPRIGATITO],@player.party.map(&:species)
  end
end
