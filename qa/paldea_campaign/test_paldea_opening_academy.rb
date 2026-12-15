require_relative "test_paldea_opening_team_star"
require_relative "paldea_opening_academy"
class AcademyEntryTest < Minitest::Test
  H=PaldeaOpeningAcademy
  def test_door_welcome_and_return
    t=MesagozaStarTest.new(:unused);t.setup
    g=t.instance_variable_get(:@global)
    d=H::DOORS.map { |mid,name| e=FarewellTest::Actor.new(name);[FarewellTest::Map.new(mid,{1=>e}),e] }
    d.each { |m,e| refute H.door_ready?(g,m,e,1) }
    assert_equal :Uva,H.edition(g).to_sym
    assert_equal :revives_granted,t.instance_variable_get(:@prologue).battle(1)
    [0,1,2].each { |i| t.action(i) }
    d.each { |m,e| assert H.door_ready?(g,m,e,1); refute H.door_ready?(g,m,e.dup,1) }
    e=FarewellTest::Actor.new(H::LOBBY)
    m=FarewellTest::Map.new(H::MAP,{2=>e})
    assert_equal :welcomed,H.welcome(global:g,map:m,event:e,id:2,say:->(s) { s=="Uva" })
    g=Marshal.load(Marshal.dump(g))
    assert H.welcomed?(g)
    assert_equal :already_welcomed,H.welcome(global:g,map:m,event:e,id:2,say:->(_) { flunk })
  end
end
