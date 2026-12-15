require "minitest/autorun"
require_relative "paldea_mochi_mayhem"
require_relative "paldea_mochi_mayhem_native"

module PaldeaBlueberryEliteLeague
  module A
    STORE=:@paldea_test_story
    def self.current_state(g); g.instance_variable_get(STORE) || {}.freeze; end
  end
  module C
    module F
      def self.owner?(map,event,id,label); map.events[id].equal?(event) && event.id==id && event.name==label; end
    end
  end
end
module PaldeaExpansionGate
  def self.base_ending?(g); PaldeaBlueberryEliteLeague::A.current_state(g)[:base]==true; end
  def self.kitakami_ending?(g); PaldeaBlueberryEliteLeague::A.current_state(g)[:teal]==true; end
  def self.blueberry_ending?(g); PaldeaBlueberryEliteLeague::A.current_state(g)[:indigo]==true; end
end
module PaldeaKitakamiEnding
  def self.state(g); PaldeaBlueberryEliteLeague::A.current_state(g).fetch(:teal_ending,{}); end
end
module PaldeaIndigoUnderdepths
  def self.state(g); PaldeaBlueberryEliteLeague::A.current_state(g).fetch(:indigo_ending,{}); end
end

M=PaldeaMochiMayhem
A=PaldeaBlueberryEliteLeague::A
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:id,:name)
Hero=Struct.new(:x,:y)
Player=Struct.new(:party)
Able=Struct.new(:able?)
Mon=Struct.new(:species,:personalID,:form,:level,:gender,:shiny?,:ability_id,:nature_id,:tera_type,:moves,:item_id)
Id=Struct.new(:id)
class Bag
  attr_accessor :full
  def initialize; @counts=Hash.new(0); end
  def quantity(it); @counts[it]; end
  def add(it,count); return false if full; @counts[it]+=count; true; end
  def remove(it,count); return false if @counts[it]<count; @counts[it]-=count; true; end
end

class PaldeaMochiMayhemTest < Minitest::Test
  def setup
    @g=Object.new
    @bag=Bag.new
    @on_map=true
    @player=Player.new([Able.new(true)])
    @ready={base:true,teal:true,indigo:true,ace_native:true,teal_ending:{step: :ended,personal_id:7}.freeze,
       indigo_ending:{step: :ended,caught:8}.freeze,other_region:{item:13}.freeze}.freeze
    @g.instance_variable_set(A::STORE,@ready)
    Object.const_set(:PaldeaAcademyAceTournament,Module.new do
      define_singleton_method(:mochi_prerequisite?) { |g| A.current_state(g)[:ace_native]==true }
    end)
    @bindings=M::OWNERS.each_with_index.to_h { |(kind,maps),idx| [kind,[maps.first,idx+1,[7,8],"Paldea: Mochi fixture #{kind}"]] }
    Object.const_set(:BLUE_PALDEA_MOCHI_BINDINGS,@bindings)
  end
  def teardown
    %i[PaldeaAcademyAceTournament BLUE_PALDEA_MOCHI_BINDINGS].each do |c|
      Object.send(:remove_const,c) if Object.const_defined?(c,false)
    end
  end
  def ctx(kind)
    mid,id,xy,n=@bindings.fetch(kind)
    actor=Actor.new(id,n)
    {global:@g,map:Map.new(mid,{id=>actor}),event:actor,id:id,hero:Hero.new(*xy),bag:@bag,
      still_here:-> { @on_map }}
  end
  def scene(kind,outcome=true,c=ctx(kind))
    M.scene(kind,c,present:-> (_k) {outcome},key_item:-> (item) {item==M::BERRY})
  end
  def fight(kind,outcome=1,player:@player,c:ctx(kind))
    M.fight(kind,c,player:player,battle:-> (_k,_c) {outcome})
  end
  def mark_until(which)
    M::ORDER.take_while { |s| s!=which }.each do |s|
      M::FIGHTS.include?(s) ? assert_equal(:won,fight(s)) : assert_equal(s,scene(s))
    end
  end
  def mon(id=512)
    Mon.new(:PECHARUNT,id,0,88,2,false,:POISONPUPPETEER,:TIMID,:POISON,M::MOVES.map { |m| Id.new(m) },nil)
  end
  def test_real_postgame_and_endings_or_nothing
    %i[base teal indigo ace_native teal_ending indigo_ending].each do |missing|
      @g.instance_variable_set(A::STORE,@ready.reject { |key| key==missing }.freeze)
      refute M.eligible?(@g)
      assert_equal :locked,scene(:gift)
      assert_equal M::EMPTY,M.state(@g)
      assert_equal 0,@bag.quantity(M::BERRY)
    end
    @g.instance_variable_set(A::STORE,@ready)
    assert M.eligible?(@g)
    Object.send(:remove_const,:PaldeaAcademyAceTournament)
    refute M.eligible?(@g)
    assert_equal(:locked,scene(:gift))
    assert_equal(@ready,A.current_state(@g))
  end
  def test_no_actor_substitution_or_travel_in_callback
    c=ctx(:gift)
    assert_equal :wrong_owner,scene(:gift,true,c.merge(id:c[:id]+1))
    assert_equal :wrong_owner,scene(:gift,true,c.merge(event:c[:event].dup))
    assert_equal :wrong_owner,scene(:gift,true,c.merge(hero:Hero.new(8,8)))
    assert_equal :wrong_owner,scene(:gift,true,c.merge(map:Map.new(8063,{c[:id]=>c[:event]})))
    assert_equal :stale,M.scene(:gift,c,present:-> (_) {@on_map=false; true},key_item:-> (_) {true})
    assert_equal @ready,A.current_state(@g)
    assert_equal 0,@bag.quantity(M::BERRY)
    @on_map=true
    Object.send(:remove_const,:BLUE_PALDEA_MOCHI_BINDINGS)
    assert_equal :wrong_owner,scene(:gift)
  end
  def test_single_claim_and_actual_key_item_consumption
    assert_equal :locked,scene(:peachys)
    @bag.add(:PECHABERRY,2)
    assert_equal :cancelled,scene(:gift,false)
    assert_equal :missing_item_data,M.scene(:gift,ctx(:gift),present:-> (_) {flunk},key_item:-> (_) {false})
    @bag.full=true
    assert_equal :pocket_full,scene(:gift)
    @bag.full=false
    @bag.add(M::BERRY,1)
    assert_equal :item_conflict,scene(:gift)
    @bag.remove(M::BERRY,1)
    assert_equal :gift,scene(:gift)
    assert_equal :locked,scene(:gift)
    assert_equal :cancelled,scene(:peachys,false)
    assert_equal 1,@bag.quantity(M::BERRY)
    assert_equal :peachys,scene(:peachys)
    assert_equal 0,@bag.quantity(M::BERRY)
    assert_equal 2,@bag.quantity(:PECHABERRY)
    assert_equal :locked,scene(:peachys)
  end
  def test_loss_draw_unavailable_and_retry_all_stages
    mark_until(:shige_aya)
    assert_equal :locked,fight(:nemona)
    M::FIGHTS.each do |kind|
      before=A.current_state(@g)
      assert_equal :need_party,fight(kind,player:Player.new([Able.new(false)]))
      assert_equal :lost,fight(kind,2)
      assert_equal :lost,fight(kind,5)
      assert_equal :unfinished,fight(kind,nil)
      assert_equal before,A.current_state(@g)
      assert_equal :won,fight(kind)
      assert_equal :locked,fight(kind)
    end
  end
  def test_native_deposit_witness_not_a_boolean_or_duplicate
    mark_until(:capture)
    c=ctx(:capture)
    assert_equal :locked,scene(:farewell)
    refute M.coach_available?(@g,:penny)
    assert_equal :cancelled,M.capture(c,owned:-> {[]},catch_mon:-> (_) {:cancelled})
    assert_equal :unfinished,M.capture(c,owned:-> {[]},catch_mon:-> (_) {true})
    assert_equal :unfinished,M.capture(c,owned:-> {[]},catch_mon:-> (_) {17})
    assert_equal :already_owned,M.capture(c,owned:-> {[mon]},catch_mon:-> (_) {flunk})
    @owned=[]
    assert_equal :captured,M.capture(c,owned:-> {@owned.dup},catch_mon:-> (fresh) {
      assert fresh.call
      @owned<<mon
      @owned.last.personalID
    })
    assert_equal 512,M.state(@g)[:caught]
    assert_equal :locked,M.capture(c,owned:-> {@owned},catch_mon:-> (_) {flunk})
    refute M.coach_available?(@g,:arven)
    assert_equal :farewell,scene(:farewell)
    %i[nemona arven penny].each { |x| assert M.coach_available?(@g,x) }
    refute M.coach_available?(@g,:kieran)
    assert_equal @ready,A.current_state(@g).reject { |k| k==M::KEY }
    assert_equal :locked,scene(:farewell)
  end
end
