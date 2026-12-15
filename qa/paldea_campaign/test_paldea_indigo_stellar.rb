require "ostruct"
require "minitest/autorun"
require_relative "paldea_blueberry_elite_roster"
require_relative "paldea_indigo_stellar_policy"
module PaldeaIndigoUnderdepths; end
require_relative "paldea_indigo_stellar_native"
P=PaldeaIndigoStellarPolicy
N=PaldeaIndigoStellarNative
PARTS=[[:NORMAL,:carmine,27],[:PSYCHIC,nil,27],[:WATER,:kieran,27]].freeze
class BallBag
  def initialize; @count=2; end
  def quantity(item); item==:ULTRABALL ? @count : 0; end
  def add(item,n); return false unless item==:ULTRABALL; @count+=n; true; end
  def remove(item,n); return false unless quantity(item)>=n; @count-=n; true; end
end
class TestStellar < Minitest::Test
  def test_segments_and_party_order
    assert_equal [27,27,46,19],P.hp_segments(100)
    (300..700).each do |hp|
      first,second,last,tail=P.hp_segments(hp)
      assert_equal hp,first+second+last
      assert_operator last, :>, tail
    end
    assert_equal [:carmine,nil,:kieran],P.plan(PARTS).map { |p| p[:ally] }
    assert_nil P.plan(PARTS.reverse)
    assert_equal [:SINISTCHA],N::ALLY[:carmine].map(&:first)
    assert_equal [:HYDRAPPLE,:DRAGONITE,:PORYGONZ,:GRIMMSNARL,:INCINEROAR],N::ALLY[:kieran].map(&:first)
    assert N::ALLY.values.flatten(1).all? { |row| row[4].nil? && row[5].nil? }
  end

  def test_native_decisions_are_required_and_loss_needs_a_fresh_sequence
    sequence=[]
    here=-> {true}
    run=->(returns) { P.run(PARTS,still_here:here,party_able:here,phase:-> (i,r) {
      sequence << [i,r.fetch(:type)]
      returns.fetch(i)
    })}
    assert_equal 2,run.call([1,2,1])
    assert_equal [[0,:NORMAL],[1,:PSYCHIC]],sequence
    sequence.clear
    assert_equal 1,run.call([1,1,1])
    assert_equal [[0,:NORMAL],[1,:PSYCHIC],[2,:WATER]],sequence
    assert_nil run.call([1,4,1]),"catch elsewhere is not a shield victory"
    assert_nil run.call([1,3,1]),"escape is not a shield victory"
    assert_equal 2,run.call([1,5,1]),"draw restarts the sequence"
    assert_nil P.run(PARTS,still_here:-> {false},party_able:here,phase:-> (*) { flunk("wrong place") })
    assert_nil P.run(PARTS,still_here:here,party_able:-> {false},phase:-> (*) { flunk("invalid party") })
  end

  def test_scripted_guaranteed_ball_capture_requires_real_storage_witness
    bag=BallBag.new
    mon=OpenStruct.new(personalID:856195,poke_ball:nil)
    correct=->(it) {it==:ULTRABALL}
    none=->(*) {false}
    assert_nil P.catch_with_ball(bag,:POTION,mon,ball_valid:correct,store:none,recorded:none)
    assert_equal 2,bag.quantity(:ULTRABALL)
    assert_nil P.catch_with_ball(bag,:ULTRABALL,mon,ball_valid:correct,store:none,recorded:none)
    assert_equal 2,bag.quantity(:ULTRABALL)
    assert_nil P.catch_with_ball(bag,:ULTRABALL,mon,ball_valid:correct,store:->(_) {true},recorded:none)
    assert_equal 2,bag.quantity(:ULTRABALL)
    seen=nil
    assert_equal 856195,P.catch_with_ball(bag,:ULTRABALL,mon,ball_valid:correct,
      store:->(v) {seen=v;true},recorded:->(v) {seen.equal?(v)})
    assert_equal 1,bag.quantity(:ULTRABALL)
    assert_equal :ULTRABALL,mon.poke_ball
  end

  def test_battle_hooks_remain_inert_for_any_other_party
    assert_equal 0,P.hit(0,false)
    assert_equal 1,P.hit(0,true)
    assert_equal 2,P.hit(1,true)
    assert_equal 2,P.hit(2,true)
    assert_operator P.shield_factor(false), :<, P.shield_factor(true)
    assert N.tera_ready?
    refute N.shielded?(OpenStruct.new(pokemon:Object.new))
    assert_nil N.defensive_type(OpenStruct.new(pokemon:Object.new))
    fake=Class.new do
      def after_battle(outcome,mode); [$PokemonGlobal.partner,outcome,mode]; end
      prepend PaldeaIndigoStellarNative::NoPartnerHeal
    end
    ally=Object.new
    $PokemonGlobal=OpenStruct.new(partner:ally)
    assert_equal [ally,1,true],fake.new.after_battle(1,true)
    begin
      N.instance_variable_set(:@active_ally,ally)
      assert_equal [nil,1,true],fake.new.after_battle(1,true)
      assert_same ally,$PokemonGlobal.partner
    ensure
      N.instance_variable_set(:@active_ally,nil)
      $PokemonGlobal=nil
    end
  end
end
