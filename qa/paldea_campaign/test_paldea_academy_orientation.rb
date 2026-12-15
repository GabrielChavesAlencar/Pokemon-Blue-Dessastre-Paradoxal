require_relative "test_paldea_opening_academy"
require_relative "paldea_academy_orientation"
class AcademyOrientationTest < Minitest::Test
  O=PaldeaAcademyOrientation
  H=O::H
  def setup
    @m=MesagozaStarTest.new(:unused);@m.setup
    @m.instance_variable_get(:@prologue).battle(1)
    [0,1,2].each { |v| @m.action(v) }
    @global=@m.instance_variable_get(:@global)
    @bag=FarewellTest::Bag.new
    @rows=O::SCENES.each_with_index.to_h { |(k,label),i| [i+1,FarewellTest::Actor.new(label)] }
    @map=FarewellTest::Map.new(O::MAP,@rows)
    @scenes=[]
  end
  def welcome
    e=FarewellTest::Actor.new(H::LOBBY)
    m=FarewellTest::Map.new(H::MAP,{1=>e})
    H.welcome(global:@global,map:m,event:e,id:1,say:->(_) { true })
  end
  def scene(phase,confirm=true)
    id=O::SCENES.keys.index(phase)+1
    O.record(global:@global,map:@map,event:@rows[id],id:id,phase:phase,
       present:->(phase,name) { @scenes<<[phase,name];confirm },
       reward:->(ph) { ph!=:cafeteria || O.stardust(@bag) })
  end
  def test_class_then_staff_and_cafe_in_either_order
    [[:staff,:cafeteria],[:cafeteria,:staff]].each do |seq|
      setup
      assert_equal :earlier_scene_required,scene(:homeroom)
      assert_equal :welcomed,welcome
      assert_equal :earlier_scene_required,scene(:director)
      assert_equal :recorded,scene(:homeroom)
      assert_equal :recorded,scene(seq[0])
      assert_equal :earlier_scene_required,scene(:director)
      assert_equal :recorded,scene(seq[1])
      assert_equal :recorded,scene(:director)
      refute O.rested?(@global)
      assert_equal :postponed,scene(:dorm,false)
      assert_equal :recorded,scene(:dorm)
      @global,@bag=Marshal.load(Marshal.dump([@global,@bag]))
      assert_equal :already_seen,scene(:cafeteria)
      assert O.rested?(@global)
      assert_equal 1,@bag.quantity(:STARDUST)
      assert @scenes.all? { |_,edition| edition=="Uva" }
    end
  end
  def test_no_flag_if_material_gift_does_not_fit
    welcome
    scene(:homeroom)
    @bag.can_accept=false
    assert_equal :reward_pending,scene(:cafeteria)
    refute O.current(@global)[:cafeteria]
    assert_equal 0,@bag.quantity(:STARDUST)
    @bag.can_accept=true
    assert_equal :recorded,scene(:cafeteria)
  end
end
