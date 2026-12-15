require "ostruct"
require "minitest/autorun"
module PaldeaBlueberryEliteLeague
  module A
    STORE=:@story
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module C
    module F
      def self.owner?(map,e,id,label); map.events[id].equal?(e) && id==e.id && e.name==label; end
    end
  end
  def self.champion?(g,b); g.champion && b.quantity(:INDIGODISK)>0; end
end
require_relative "paldea_indigo_underdepths"
require_relative "paldea_indigo_depths_entry"
D=PaldeaIndigoUnderdepths
Q=PaldeaIndigoDepthsEntry
D.install_bindings!(elevator:[8056,[18,23],"Lab"],return_to_lab:[8057,[85,30],"Indigo exit"])
class TestDepthsEntry < Minitest::Test
  def setup
    @global=OpenStruct.new(champion:true)
    @bag=Object.new
    def @bag.quantity(it); it==:INDIGODISK ? 1 : 0; end
    @global.instance_variable_set(:@story,{D::KEY=>D::EMPTY.merge(step: :disk).freeze,foreign:75}.freeze)
  end
  def ctx(kind)
    m,p,n=kind==:elevator ? [8056,[18,23],"Lab"] : [8057,[85,30],"Indigo exit"]
    e=OpenStruct.new(id:9,name:n)
    {global:@global,bag:@bag,map:OpenStruct.new(map_id:m,events:{9=>e}),event:e,id:9,
     hero:OpenStruct.new(x:p[0],y:p[1]),still_here:-> {true}}
  end
  def test_entry_does_not_skip_return_or_spoof_owner
    e=ctx(:elevator)
    assert_equal :wrong_owner,Q.redirect(e.merge(event:e[:event].dup),edition: :Scarlet,confirm:-> {true})
    refute Q.return_route?(ctx(:return))
    assert_equal :locked,Q.redirect(e,edition: :missing,confirm:-> {true})
    assert_equal :locked,Q.redirect(e,edition: :Scarlet,confirm:-> {false})
    assert_equal :disk,D.state(@global)[:step]
    assert_equal :redirect,Q.redirect(e,edition: :Scarlet,confirm:-> {true})
    assert_equal :exploring,D.state(@global)[:step]
    assert Q.return_route?(ctx(:return))
    assert_equal :locked,Q.redirect(e,edition: :Violet,confirm:-> {true})
    assert_equal :declined,Q.redirect(e,edition: :Scarlet,confirm:-> {false})
    assert_equal :redirect,Q.redirect(e,edition: :Scarlet,confirm:-> {true})
    assert_equal 75,D::A.current_state(@global)[:foreign]
    @global.champion=false
    refute Q.return_route?(ctx(:return))
    assert_equal :locked,Q.redirect(e,edition: :Scarlet,confirm:-> {true})
  end
  def test_no_configuration_may_override_existing_or_unknown_map
    assert_raises(ArgumentError) { D.install_bindings!(falsetransfer:[8057,[1,2],"Fake"]) }
    assert_raises(ArgumentError) { D.install_bindings!(elevator:[8002,[18,23],"Lab"]) }
    assert_raises(ArgumentError) { D.install_bindings!(elevator:[8056,[18,24],"Lab"]) }
  end
end
