require "minitest/autorun"
require_relative "unova_windows_physical_gift"

module BlueRegions
  def self.snapshot; $scope; end
end
module BlueMapIDLabRegionalStart
  def self.prologue_pending?(region); region=="UNOVA" && $pending; end
  def self.record_prologue_starter!(region,mon)
    return false unless region=="UNOVA" && !$refuse && $player.party==[mon]
    $pending=false
    $recorded=mon
    true
  end
end
module GameData
  class Species
    def self.get(id); Struct.new(:name).new(id.to_s); end
  end
end
Pokemon=Struct.new(:species,:level)
def pbMapInterpreter; $interpreter; end
def _INTL(text); text; end
def pbMessage(_text,opts,index)
  raise "menu leaked" unless opts==%w[SNIVY TEPIG OSHAWOTT Voltar] && index==3
  $calls+=1
  $during.call if $during
  $choice
end
class PhysicalUnovaGift < Minitest::Test
  def setup
    $scope={"initial"=>"UNOVA","current"=>"UNOVA"}
    $pending=true
    $refuse=false
    $calls=0
    $during=nil
    $recorded=nil
    $choice=0
    @seen=[]
    @owned=[]
    seen,owned=@seen,@owned
    dex=Object.new
    dex.define_singleton_method(:register) { |mon| seen << mon }
    dex.define_singleton_method(:set_owned) { |sp| owned << sp }
    $player=Struct.new(:party,:pokedex).new([],dex)
    $game_player=Struct.new(:x,:y,:direction).new(8,6,8)
    script=Struct.new(:code,:parameters).new(355,["BlueUnovaMapIDPhysicalGift.play"])
    event=Struct.new(:x,:y,:trigger,:list).new(8,5,0,[script])
    $game_map=Struct.new(:map_id,:events).new(4000,{2=>event})
    $interpreter=Object.new
    $interpreter.instance_variable_set(:@event_id,2)
  end

  def test_every_choice_and_one_time_physical_grant
    [:SNIVY,:TEPIG,:OSHAWOTT].each_with_index do |species,index|
      setup
      $choice=index
      assert BlueUnovaMapIDPhysicalGift.play
      assert_same $recorded,$player.party.fetch(0)
      assert_equal [species,5],[$recorded.species,$recorded.level]
      assert_equal [$recorded],@seen
      assert_equal [species],@owned
      refute BlueUnovaMapIDPhysicalGift.play
      assert_equal 1,$calls
    end
  end

  def test_cancel_and_record_refusal_do_not_change_party_or_dex
    $choice=3
    refute BlueUnovaMapIDPhysicalGift.play
    $choice=0
    $refuse=true
    refute BlueUnovaMapIDPhysicalGift.play
    assert_empty $player.party
    assert_empty @seen
    assert_empty @owned
    assert $pending
  end

  def test_invalid_position_event_and_visiting_region_never_prompt
    $game_player.direction=2
    refute BlueUnovaMapIDPhysicalGift.play
    $game_player.direction=8
    $interpreter.instance_variable_set(:@event_id,1)
    refute BlueUnovaMapIDPhysicalGift.play
    $interpreter.instance_variable_set(:@event_id,2)
    $scope["initial"]="KANTO"
    refute BlueUnovaMapIDPhysicalGift.play
    assert_equal 0,$calls
  end

  def test_rechecks_after_prompt_and_rejects_nested_call
    $during=proc {
      refute BlueUnovaMapIDPhysicalGift.play
      $scope["current"]="KANTO"
    }
    refute BlueUnovaMapIDPhysicalGift.play
    assert_equal 1,$calls
    assert_empty $player.party
  end
end
