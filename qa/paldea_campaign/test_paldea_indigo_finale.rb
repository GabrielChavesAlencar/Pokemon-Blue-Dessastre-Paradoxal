require "ostruct"
require "minitest/autorun"
module PaldeaBlueberryCampus
  module A
    STORE=:@story
    def self.current_state(g); g.instance_variable_get(STORE) || {}.freeze; end
  end
  module F
    def self.owner?(map,event,i,label); map.events[i].equal?(event) && event.id==i && event.name==label; end
  end
  def self.open?(g,b); g.open==true && b.card; end
  def self.state(g); g.campus; end
end
module PaldeaBlueberryLaceyTrial
  def self.cleared?(g,_); g.lacey==true; end
end
module PaldeaBlueberryEliteTrials
  def self.cleared?(who,g,_); g.trials.include?(who); end
end
require_relative "paldea_blueberry_elite_roster"
require_relative "paldea_blueberry_elite_league"
require_relative "paldea_indigo_underdepths"
L=PaldeaBlueberryEliteLeague
D=PaldeaIndigoUnderdepths
class Bag
  attr_accessor :card,:full
  def initialize; @items=Hash.new(0); @card=true; end
  def quantity(k); @items[k]; end
  def add(k,n); return false if @full; @items[k]+=n; true; end
  def remove(k,n); @items[k]-=n; true; end
end
Player=Struct.new(:party,:money) do
  def heal_party; end
end
class TestIndigoFinale < Minitest::Test
  def setup
    @g=OpenStruct.new(open:true,campus:{step: :member},lacey:true,trials:[:amarys,:drayton,:crispin])
    @g.instance_variable_set(:@story,{kanto:82}.freeze)
    @bag=Bag.new
    @p=Player.new([OpenStruct.new(able?:true),OpenStruct.new(able?:true)],20)
    @yes=-> {true}
    @no=-> {false}
    @item=-> (*_) {true}
  end
  def ctx(kind,mod=L)
    labels=mod==L ? mod::MAPS : mod::MAPS
    label=[:kieran,:stellar].include?(kind) && mod==D ? "Finale" : kind.to_s
    e=OpenStruct.new(id:2,name:label)
    {global:@g,bag:@bag,map:OpenStruct.new(map_id:labels.fetch(kind),events:{2=>e}),event:e,id:2,
     hero:OpenStruct.new(x:1,y:2),still_here:-> {true}}
  end
  def with_fixture
    Object.const_set(:BLUE_PALDEA_BB_LEAGUE,L::MAPS.to_h { |k,v| [k,[v,[1,2],k.to_s]] })
    Object.const_set(:BLUE_PALDEA_BB_UNDERDEPTHS,D::MAPS.to_h { |k,v| [k,[v,[1,2],[:kieran,:stellar].include?(k) ? "Finale" : k.to_s]] })
    yield
  ensure
    Object.send(:remove_const,:BLUE_PALDEA_BB_LEAGUE) if Object.const_defined?(:BLUE_PALDEA_BB_LEAGUE)
    Object.send(:remove_const,:BLUE_PALDEA_BB_UNDERDEPTHS) if Object.const_defined?(:BLUE_PALDEA_BB_UNDERDEPTHS)
  end
  def bout(kind,answer=1,c=ctx(kind))
    L.challenge(kind,c,player:@p,battle:->(who,roster) {
      assert_equal kind,who
      assert_same L::R::TEAMS.fetch(kind),roster
      answer
    })
  end
  def champion
    [:amarys,:lacey,:crispin,:drayton].each { |x| assert_equal :won,bout(x) }
    assert_equal :registered,L.register(ctx(:register),confirm:@yes)
    assert_equal :won,bout(:kieran)
    assert L.champion?(@g,@bag)
  end

  def test_source_is_sealed_without_routes
    assert_equal :wrong_owner,bout(:crispin)
    assert_equal :wrong_owner,D.step(:briar,ctx(:briar,D),present:@yes)
    assert_equal({kanto:82},L::A.current_state(@g))
  end
  def test_team_shape_and_authenticity
    assert_equal 5,L::R::TEAMS.size
    L::R::TEAMS.each_value do |t|
      assert_equal 6,t.size
      assert_equal [nil]*5,t.first(5).map { |r| r[5] }
      t.each { |r| assert_equal 4,r[3].uniq.size }
    end
    assert_equal [:ROTOM,77,:LEVITATE],L::R::TEAMS[:crispin][0].first(3)
    assert_equal 1,L::R::TEAMS[:crispin][0][6]
    assert_equal 1,L::R::TEAMS[:amarys][1][6]
    assert_equal 1,L::R::TEAMS[:lacey][3][6]
    assert_equal :FIGHTING,L::R::TEAMS[:kieran].last[5]
    assert_includes L::R::TEAMS[:drayton].last[3],:DRAGONPULSE
    assert_equal [:NORMAL,:PSYCHIC,:WATER],D::PARTS.map(&:first)
  end
  def test_trial_locks_losses_wrong_event_duplicate_reward
    with_fixture do
      @g.lacey=false
      assert_equal :locked,bout(:lacey)
      @g.trials=[]
      assert_equal :locked,bout(:crispin)
      @g.trials=[:crispin]
      assert_equal :wrong_owner,bout(:crispin,1,ctx(:crispin).merge(id:9))
      assert_equal :locked,bout(:kieran)
      assert_equal :locked,L.register(ctx(:register),confirm:@yes)
      assert_equal :lost,bout(:crispin,2)
      assert_equal :unfinished,bout(:crispin,3)
      assert_equal 20,@p.money
      c=ctx(:crispin)
      assert_equal :unfinished,L.challenge(:crispin,c,player:@p,battle:->(*_) { c[:hero].x=2;1 })
      assert_equal [],L.state(@g)[:won]
      assert_equal :won,bout(:crispin)
      assert_equal 12660,@p.money
      assert_equal :already_won,bout(:crispin)
      assert_equal :missing_asset,L.reward(:crispin,ctx(:crispin),item_ok:@no)
      @bag.full=true
      assert_equal :pocket_full,L.reward(:crispin,ctx(:crispin),item_ok:@item)
      @bag.full=false
      assert_equal :received,L.reward(:crispin,ctx(:crispin),item_ok:@item)
      assert_equal :already_claimed,L.reward(:crispin,ctx(:crispin),item_ok:@item)
      assert_equal 1,@bag.quantity(:TM207)
      assert_equal 82,L::A.current_state(@g)[:kanto]
    end
  end
  def test_both_paradox_profiles_and_stellar_checkpoint
    [:Scarlet,:Violet].each do |edition|
      setup
      with_fixture do
        assert_equal :locked,D.step(:briar,ctx(:briar,D),present:@yes)
        champion
        assert_equal :received,L.reward(:kieran,ctx(:master_ball),item_ok:@item)
        assert_equal :already_claimed,L.reward(:kieran,ctx(:master_ball),item_ok:@item)
        assert_equal :locked,D.step(:geeta,ctx(:geeta,D),present:@yes)
        assert_equal :briefed,D.step(:briar,ctx(:briar,D),present:@yes)
        assert_equal :disk,D.step(:geeta,ctx(:geeta,D),present:@yes,item_ok:@item)
        assert_equal 1,@bag.quantity(:INDIGODISK)
        assert_equal :locked,D.step(:elevator,ctx(:elevator,D),edition: :other,present:@yes)
        assert_equal :exploring,D.step(:elevator,ctx(:elevator,D),edition:edition,present:@yes)
        assert_equal :locked,D.blocker(:garganacl,ctx(:garganacl,D),player:@p,battle:@yes)
        D::BLOCKERS.each do |b|
          assert_equal :lost,D.blocker(b,ctx(b,D),player:@p,battle:->(*_) {2})
          refute D.barrier_open?(b,@g)
          assert_equal :cleared,D.blocker(b,ctx(b,D),player:@p,battle:->(k,profile) {
            assert_equal b,k
            assert_equal edition==:Scarlet ? :SANDYSHOCKS : :IRONTHORNS,profile[0] if b==:paradox
            1
          })
          assert D.barrier_open?(b,@g)
        end
        c=ctx(:kieran,D)
        no_end=-> {refute L::A.current_state(@g).key?(D::ENDING)}
        no_end.call
        assert_equal :locked,D.step(:epilogue,ctx(:epilogue,D),present:@yes)
        assert_equal :lost,D.finale(c,c,player:@p,duel:->(r) {assert_equal 1,r[2];1},
          raid:->(r,parts) {assert_equal 2,r[2];assert_same D::PARTS,parts;2})
        assert_equal :exploring,D.state(@g)[:step]
        assert_equal :stellar_won,D.finale(c,c,player:@p,duel:->(_) {1},raid:->(*_) {1})
        assert_equal :unfinished,D.capture(ctx(:capture,D),owned:-> {[]},catch_mon:->(*_) {101})
        owned=[]
        assert_equal :captured,D.capture(ctx(:capture,D),owned:-> {owned},catch_mon:->(sp,lev) {
          owned << OpenStruct.new(species:sp,level:lev,personalID:100,form:0,shiny?:false)
          100
        })
        no_end.call
        assert_equal :ended,D.step(:epilogue,ctx(:epilogue,D),present:@yes)
        assert L::A.current_state(@g)[D::ENDING]
      end
    end
  end
end
