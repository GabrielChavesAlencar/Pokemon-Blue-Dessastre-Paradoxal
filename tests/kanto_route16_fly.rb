# frozen_string_literal: true
require "minitest/autorun"
require_relative "../scripts/regions/KantoRoute16Fly"
class TestKantoRoute16Fly < Minitest::Test
  G=BlueKantoRoute16Fly
  Map=Struct.new(:map_id,:events)
  Actor=Struct.new(:name,:x,:y)
  Point=Struct.new(:x,:y)
  Move=Struct.new(:id,:move,:hm,:consumable) { def is_HM?; hm; end }
  class Bag
    attr_accessor :full
    def initialize; @items=[]; @full=false; end
    def can_add?(id,count); !@full; end
    def add(id,count); return false unless can_add?(id,count); @items << id; true; end
    def has?(id); @items.include?(id); end
    def remove(id); @items.delete(id); end
  end
  class Database
    def initialize(move, hm=true, consumable=false); @move=move; @hm=hm; @consumable=consumable; end
    def exists?(id); [:HM01,:HM02].include?(id); end
    def get(id); Move.new(id,@move,@hm,@consumable); end
  end
  def setup
    @actor=Actor.new("Kanto: Route 16 Fly gift [QA]",4,4)
    @map=Map.new(501,{7=>@actor})
    @expected=[501,7,@actor.name,[4,4],[4,5]]
    @bag=Bag.new
    @progress={}
  end
  def give(**opts)
    G.receive(**{map:@map,event:@actor,player:Point.new(4,5),expected:@expected,progress:@progress,
                 bag:@bag,item_db:Database.new(:FLY)}.merge(opts))
  end
  def test_full_bag_retry_and_save_reload
    @bag.full=true
    assert_equal :bag_full,give
    assert_empty @progress
    @bag.full=false
    assert_equal :received,give
    assert @bag.has?(:HM02)
    @bag.remove(:HM02)
    @progress=Marshal.load(Marshal.dump(@progress))
    assert_equal :already_received,give
    refute @bag.has?(:HM02)
  end
  def test_exact_owner_and_item_do_not_change_other_state
    assert_equal :closed,give(expected:nil)
    assert_equal :closed,give(map:Map.new(500,{7=>@actor}))
    assert_equal :closed,give(event:@actor.dup)
    assert_equal :closed,give(player:Point.new(3,5))
    assert_equal :unavailable,give(item_db:Database.new(:CUT))
    assert_equal :unavailable,give(item_db:Database.new(:FLY,false))
    assert_equal :unavailable,give(item_db:Database.new(:FLY,true,true))
    @bag.add(:HM02,1)
    assert_equal :already_owned,give
    assert_empty @progress
  end
  def test_cut_needs_exact_hm_and_local_cascade_and_real_field_authorization
    @actor.name="CutTree"
    head=[501,7,"CutTree",[4,4],nil]
    input={map:@map,event:@actor,player:Point.new(4,5),expected:head,state:{"current"=>"KANTO"},
           bag:@bag,item_db:Database.new(:CUT),badges:["CASCADE"],field:->(m){ m==:CUT ? :allowed : :native }}
    refute G.cut_ready?(**input)
    @bag.add(:HM01,1)
    assert G.cut_ready?(**input)
    refute G.cut_ready?(**input.merge(badges:["THUNDER"]))
    refute G.cut_ready?(**input.merge(state:{"current"=>"JOHTO"}))
    refute G.cut_ready?(**input.merge(item_db:Database.new(:FLASH)))
    refute G.cut_ready?(**input.merge(item_db:Database.new(:CUT,false)))
    refute G.cut_ready?(**input.merge(field:->(_){:native}))
    refute G.cut_ready?(**input.merge(event:@actor.dup))
    refute G.cut_ready?(**input.merge(player:Point.new(2,4)))
  end
end
