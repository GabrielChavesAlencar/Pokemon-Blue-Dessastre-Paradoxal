# frozen_string_literal: true
require "minitest/autorun"
require_relative "paldea_cue_policy"

class PaldeaCuePolicyTest < Minitest::Test
  P=PaldeaCuePolicy
  def cue(map,kind,role=nil,explicit=nil,asset=true)
    P.cue(map_id:map,kind:kind,role:role,explicit:explicit,available:->(_id) { asset })
  end
  def test_honors_other_regions_and_explicit_scene_cues
    assert_equal [:stock,nil],cue(352,:wild)
    assert_equal [:explicit,:mute],cue(8012,:wild,nil,:mute)
    assert_equal [:explicit,""],cue(8012,:wild,nil,"")
    assert_equal [:missing_asset,"SV021"],cue(8012,:wild,nil,nil,false)
    assert_equal [:stock,nil],cue(8087,:field)
  end
  def test_separates_owned_boss_and_ordinary_music
    assert_equal [:use,"SV020"],cue(8012,:field)
    assert_equal [:use,"SV021"],cue(8012,:wild)
    assert_equal [:use,"SV016"],cue(8029,:owned_battle,:guided_grotto)
    assert_equal [:use,"SV010"],cue(8029,:wild)
    assert_equal [:use,"SV417"],cue(8056,:field,:zero_lab_protocol)
    assert_equal [:use,"SV419"],cue(8056,:owned_battle,:zero_protocol)
    assert_equal [:use,"SV422"],cue(8002,:field,:the_way_home)
    assert_equal [:stock,nil],cue(8063,:field,:the_way_home)
  end
  def test_expansion_field_and_ordinary_battle_use_the_right_palettes
    assert_equal [:use,"SV504"],cue(8063,:field)
    assert_equal [:use,"SV507"],cue(8066,:wild)
    assert_equal [:use,"SV535"],cue(8083,:field)
    assert_equal [:use,"SV534"],cue(8083,:wild)
    assert_equal [:use,"SV611"],cue(8083,:owned_battle,:bb_elite_four)
    assert_equal [:stock,nil],cue(8002,:owned_battle,:bb_elite_four)
  end
end
