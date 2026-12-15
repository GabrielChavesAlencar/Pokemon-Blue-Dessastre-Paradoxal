require_relative "test_paldea_opening_capture"
require_relative "paldea_opening_cove"
class PaldeaOpeningCoveTest < Minitest::Test
  V=PaldeaOpeningCove
  C=PaldeaOpeningCapture
  A=PaldeaOpeningStarter
  Bag=Class.new(FarewellTest::Bag) do
    attr_accessor :broken
    def remove(id,n)
      return false if quantity(id)<n
      pockets[0][id]=quantity(id)-n
      !@broken
    end
  end

  def setup
    @global=Object.new
    @global.instance_variable_set(A::STORE,{
      A::Fact::KEY=>{"schema"=>A::Fact::SCHEMA,"species"=>"SPRIGATITO","origin"=>A::Fact::OWNER,"map"=>8000},
      "nemona_beach_result"=>"win","nemona_beach_dex"=>true,"mom_farewell"=>true,
      C::READY=>true,C::CAUGHT=>true,C::DONE=>true})
    @npc=FarewellTest::Actor.new(V::NAME)
    @map=FarewellTest::Map.new(V::MAP,{5=>@npc})
    @bag=Bag.new
    @bag.add_all(PaldeaOpeningFarewell::ITEM,1)
    @seen=[]
  end

  def contact(edition:"scarlet",id:5,confirm:true)
    V.contact(global:@global,bag:@bag,map:@map,event:@npc,id:id,edition:edition,
      species_available:->(s) { [:KORAIDON,:MIRAIDON].include?(s) },
      accept:->(s) { @seen << s; confirm })
  end

  def test_each_edition_once_persisted_and_not_swappable
    V::VARIANTS.each do |edition,species|
      setup
      assert_equal :fed,contact(edition:edition)
      assert_equal [species],@seen
      assert_equal 0,@bag.quantity(PaldeaOpeningFarewell::ITEM)
      @global,@bag=Marshal.load(Marshal.dump([@global,@bag]))
      assert_equal species,V.companion(@global)
      assert V.fed?(@global)
      assert_equal :already_fed,contact(edition:nil)
      other=(V::VARIANTS.keys-[edition]).first
      assert_equal :edition_conflict,contact(edition:other)
      assert_equal [species],@seen
    end
  end

  def test_cancel_and_partial_bag_failure_leave_sandwich
    assert_equal :postponed,contact(confirm:false)
    assert_nil V.companion(@global)
    @bag.broken=true
    assert_equal :delivery_failed,contact
    assert_equal 1,@bag.quantity(PaldeaOpeningFarewell::ITEM)
    assert_nil V.companion(@global)
    refute V.fed?(@global)
  end

  def test_no_inferred_edition_or_wrong_owner_or_premature_scene
    assert_equal :wrong_owner,contact(id:4)
    assert_equal :edition_required,contact(edition:nil)
    @global.instance_variable_set(A::STORE,A.current_state(@global).merge(C::DONE=>false))
    assert_equal :tutorial_required,contact
    assert_empty @seen
    assert_equal 1,@bag.quantity(PaldeaOpeningFarewell::ITEM)
  end
end
