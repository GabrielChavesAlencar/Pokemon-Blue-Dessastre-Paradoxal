require_relative "../mapid_lab/paldea_a03_historical_first_partner"
require_relative "paldea_opening_starter"
require_relative "paldea_opening_farewell"
require "minitest/autorun"
class FarewellTest < Minitest::Test
  F=PaldeaOpeningFarewell
  A=PaldeaOpeningStarter
  Map=Struct.new(:map_id,:events)
  Actor=Struct.new(:name)
  Player=Struct.new(:money)
  class Bag
    attr_accessor :can_accept, :fail_item
    attr_reader :pockets
    def initialize
      @pockets=[{POTION:2}]
      @can_accept=true
    end
    def can_add?(item,_qty); @can_accept; end
    def quantity(item); @pockets[0].fetch(item,0); end
    def add_all(item,qty)
      return false if @fail_item==item
      @pockets[0][item]=quantity(item)+qty
      true
    end
  end
  def setup
    @state=Object.new
    @mom=Actor.new(F::SCENE)
    @map=Map.new(8000,{1=>@mom})
    @player=Player.new(3000)
    @bag=Bag.new
  end
  def after_beach(outcome="win")
    @state.instance_variable_set(A::STORE,{
      A::Fact::KEY=>{"schema"=>A::Fact::SCHEMA,"species"=>"FUECOCO","origin"=>A::Fact::OWNER,"map"=>8000},
      "nemona_beach_result"=>outcome,"nemona_beach_dex"=>true})
  end
  def claim
    F.claim(global:@state,player:@player,bag:@bag,map:@map,event:@mom,id:1,registration:-> { F::ITEM })
  end
  def test_win_and_loss_qualify_but_no_duplicates
    %w[win loss].each do |outcome|
      setup
      after_beach(outcome)
      refute F.finished?(@state)
      assert_equal :delivered,claim
      assert F.finished?(@state)
      assert_equal [1,7,13000],[@bag.quantity(F::ITEM),@bag.quantity(:POTION),@player.money]
      @state,@bag,@player=Marshal.load(Marshal.dump([@state,@bag,@player]))
      assert_equal :already_delivered,claim
      assert_equal [1,7,13000],[@bag.quantity(F::ITEM),@bag.quantity(:POTION),@player.money]
    end
  end
  def test_no_shortcut_before_dex_or_when_wrong_map
    assert_equal :beach_required,claim
    after_beach
    @map.map_id=8028
    assert_equal :wrong_owner,claim
    refute F.finished?(@state)
    assert_equal [0,2,3000],[@bag.quantity(F::ITEM),@bag.quantity(:POTION),@player.money]
  end
  def test_full_bag_is_atomic_even_if_second_add_fails
    after_beach
    @bag.can_accept=false
    assert_equal :bag_full,claim
    @bag.can_accept=true
    @bag.fail_item=F::ITEM
    assert_equal :bag_full,claim
    refute F.finished?(@state)
    assert_equal [0,2,3000],[@bag.quantity(F::ITEM),@bag.quantity(:POTION),@player.money]
    @bag.fail_item=nil
    assert_equal :delivered,claim
  end
  def test_registration_uses_essentials_item_fields
    keys=Struct.new(:pocket) { def is_key_item?; true; end }.new(8)
    item=Class.new do
      class << self
        attr_accessor :fields,:keys
        def get(id); raise unless id==:BICYCLE; keys; end
        def exists?(_); false; end
        def register(fields); self.fields=fields; end
      end
    end
    item.keys=keys
    game_data=Module.new
    game_data.const_set(:Item,item)
    Object.const_set(:GameData,game_data)
    assert_equal F::ITEM,F.register_lunch
    assert_equal "Sanduíche da Mãe",item.fields[:real_name]
    assert_equal 8,item.fields[:pocket]
    assert_includes item.fields[:flags],"KeyItem"
    refute item.fields[:consumable]
  ensure
    Object.send(:remove_const,:GameData) if Object.const_defined?(:GameData,false)
  end
  def test_gate_checks_real_event_identity_in_both_maps
    after_beach
    claim
    $PokemonGlobal=@state
    F::GATES.each do |mid,name|
      actor=Actor.new(name)
      $game_map=Map.new(mid,{8=>actor})
      assert F.gate_ready?(8,actor)
      refute F.gate_ready?(8,Actor.new(name))
      refute F.gate_ready?(7,actor)
    end
  ensure
    $game_map=$PokemonGlobal=nil
  end
end
