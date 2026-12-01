# Award and item use under the original 113 field policy. Do not change it.
require "minitest/autorun"
FieldItem = Struct.new(:id, :move, :hm) { def is_HM?; hm; end }
module GameData
  module Item
    def self.try_get(id); @rows[id]; end
    def self.exists?(id); @rows.key?(id); end
    def self.each(&block); @rows.values.each(&block); end
    def self.rows=(rows); @rows=rows; end
  end
end
load File.expand_path("../scripts/regions/KantoK04Field.rb",__dir__)
load File.expand_path("../scripts/battle_polish/RegionalPolicy.rb",__dir__)
TestBag=Class.new do
  def initialize(items=[]); @rows=items.tally; end
  def has?(id); @rows.fetch(id,0)>0; end
  def count(id); @rows.fetch(id,0); end
  def add(id); @rows[id]=count(id)+1; end
end
Pokedex=Struct.new(:count) { def owned_count(region); raise unless region==0; count; end }
module BlueKantoPilot
  class << self
    attr_accessor :data, :on_receive
    def kanto_current?; true; end
    def kanto_map_id(n); raise unless n==21; 600; end
    def progress; data; end
    def pbReceiveItem(i); on_receive.call(i); end
    def pbMessage(*); end
    def t(*s); s.first; end
  end
end
module BlueRegions
  def self.field_access(state,region,action,proof)
    raise unless region=="KANTO" && action=="FLASH" && !proof
    state.fetch("boulder",false) ? :tool : :badge
  end
end
module BlueRegionalPolicy
  class << self
    attr_accessor :fake
    def state; fake; end
  end
end
class Route2FlashTest < Minitest::Test
  NEW_HM=:BLUE_KANTO_HM_FLASH
  RECEIPT="KANTO_021_FLASH_AIDE"
  PC=Struct.new(:items)
  def setup
    # HM05 is Waterfall on the pinned Decades PBS. TM70 is not an HM.
    GameData::Item.rows={
      HM05:FieldItem.new(:HM05,:WATERFALL,true),
      TM70:FieldItem.new(:TM70,:FLASH,false),
      NEW_HM=>FieldItem.new(NEW_HM,:FLASH,true)}
    $game_map=Struct.new(:map_id).new(600)
    $player=Struct.new(:pokedex).new(Pokedex.new(9))
    $PokemonGlobal=Struct.new(:pcItemStorage).new(PC.new([]))
    $bag=TestBag.new([:HM05,:TM70])
    BlueKantoPilot.data={}
    @awards=[]
    BlueKantoPilot.on_receive=->(id) { @awards<<id; $bag.add(id); true }
    BlueRegionalPolicy.fake={"current"=>"KANTO","boulder"=>true}
  end
  def test_only_waterfall_and_flash_tm_do_not_unlock_kanto_flash
    refute BlueKantoPilot.route2_flash
    assert_empty @awards
    refute BlueKantoPilot.progress.fetch("pilot_items").include?(RECEIPT)
  end
  def test_qualified_new_award_and_legacy_receipt_recovery_are_idempotent
    [false,true].each do |legacy|
      setup
      if legacy
        BlueKantoPilot.data={"pilot_items"=>[RECEIPT]}
      else
        $player.pokedex.count=10
      end
      3.times { assert BlueKantoPilot.route2_flash }
      assert_equal [NEW_HM], @awards
      assert_equal [RECEIPT], BlueKantoPilot.data.fetch("pilot_items")
      assert_equal 1,$bag.count(:HM05)
      assert_equal 1,$bag.count(NEW_HM)
      # Remove the legacy numbered item from the test bag only. This proves
      # Flash is recognized via the stock canonical lookup, not HM05.
      $bag=TestBag.new([NEW_HM])
      assert BlueRegionalPolicy.hm_owned?(:FLASH)
    end
  end
  def test_correct_flash_in_pc_not_duplicated_but_wrong_item_is_not_proof
    $PokemonGlobal.pcItemStorage.items=[[:HM05,1],[NEW_HM,1]]
    assert BlueKantoPilot.route2_flash
    assert_empty @awards
    $PokemonGlobal.pcItemStorage.items=[[:HM05,1]]
    $player.pokedex.count=10
    assert BlueKantoPilot.route2_flash
    assert_equal [NEW_HM],@awards
  end
  def test_boulder_and_party_rules_with_only_the_canonical_flash_item
    $bag=TestBag.new([NEW_HM])
    compatible=Class.new do
      def egg?; false; end
      def fainted?; false; end
      def compatible_with_move?(move); move == :FLASH; end
    end.new
    $player=Struct.new(:pokedex,:party).new(Pokedex.new(10),[compatible])
    BlueRegionalPolicy.fake={"current"=>"KANTO","boulder"=>false}
    assert_equal :badge, BlueRegionalPolicy.field_result(:FLASH,compatible)
    BlueRegionalPolicy.fake["boulder"]=true
    assert_equal :allowed, BlueRegionalPolicy.field_result(:FLASH,compatible)
  end
  def test_failed_bag_award_keeps_receipt_retryable
    $player.pokedex.count=10
    BlueKantoPilot.on_receive=->(_id) { false }
    refute BlueKantoPilot.route2_flash
    assert_empty BlueKantoPilot.data.fetch("pilot_items")
  end
  def test_fr_lg_compatible_hm05_remains_supported
    GameData::Item.rows={HM05:FieldItem.new(:HM05,:FLASH,true)}
    $bag=TestBag.new([:HM05])
    assert BlueRegionalPolicy.hm_owned?(:FLASH)
    assert BlueKantoPilot.route2_flash
    assert_empty @awards
  end
end
