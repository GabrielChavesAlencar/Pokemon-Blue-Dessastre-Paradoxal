require "minitest/autorun"

module PaldeaTreasureHunt
  module A
    STORE=:@ledger
    def self.current_state(g); g.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(m,e,id,n); e && m.events[id].equal?(e) && e.name==n; end
  end
  def self.announced?(g); A.current_state(g)[:announced]==true; end
end

BLUE_PALDEA_BB_LOCATIONS={
    invitation:[8031,[19,14],"Cyrano Academy"],
    lacey:[8081,[32,34],"Lacey"],
    terarium:[8081,[33,33],"Terarium desk"],
    home:[8081,[35,35],"Cyrano deck"],
    from_plaza:[8086,[30,19],"Central Plaza return"],
}.freeze

require_relative "paldea_expansion_gate"
require_relative "paldea_blueberry_opening"

class BlueberryOpeningTest < Minitest::Test
  B=PaldeaBlueberryOpening
  G=PaldeaExpansionGate
  Map=Struct.new(:map_id,:events)
  Pos=Struct.new(:x,:y)
  Actor=Struct.new(:name)
  Mon=Struct.new(:able) do
    def able?; able; end
  end
  Player=Struct.new(:money,:party,:healed) do
    def heal_party; self.healed+=1; party.each { |mon| mon.able=true }; end
  end
  Bag=Struct.new(:items,:space) do
    def has?(item); items.include?(item); end
    def add(item); return false unless space; items<<item; true; end
  end

  def setup
    @global=Object.new
    @bag=Bag.new([],true)
    @player=Player.new(100,[Mon.new(true),Mon.new(true)],0)
  end

  def flags(base,kitakami)
    @global.instance_variable_set(B::A::STORE,{announced:true,G::BASE_ENDING=>base,G::TEAL_MASK_ENDING=>kitakami,other:101}.freeze)
  end

  def args(key)
    mid,xy,label=BLUE_PALDEA_BB_LOCATIONS.fetch(key)
    e=Actor.new(label)
    {global:@global,map:Map.new(mid,{1=>e}),event:e,id:1,hero:Pos.new(*xy)}
  end

  def invitation(show=true,**changes)
    B.start(**args(:invitation).merge(changes),present:-> { show },still_here:-> { true })
  end

  def trainer(outcome,&block)
    B.challenge(**args(:lacey),player:@player,battle:->(team) { block&.call(team); outcome })
  end

  def travel(key)
    B.transfer?(key,**args(key),bag:@bag)
  end

  def test_requires_two_endings_and_real_cyrano
    [[false,false],[true,false],[false,true]].each do |a,b|
      flags(a,b)
      assert_equal :locked,invitation
      assert_nil B.phase(@global)
      refute travel(:home)
    end
    flags(true,true)
    assert_equal :wrong_owner,invitation(true,id:2)
    assert_equal :declined,invitation(false)
    assert_equal :locked,trainer(1)
    assert_equal :travel,invitation
    assert_equal :invited,B.phase(@global)
    assert travel(:home)
    refute travel(:from_plaza)
  end

  def test_real_battle_required_and_only_winners_receive_money
    flags(true,true)
    invitation
    @player.party.last.able=false
    assert_equal :need_two,trainer(1)
    @player.party.last.able=true
    assert_equal :unfinished,trainer(nil)
    assert_equal :invited,B.phase(@global)
    assert_equal :lacey_won,trainer(1) { |team|
      assert_equal [:PLUSLE,:MINUN,:EXCADRILL],team.map(&:first)
      assert_equal [70,70,72],team.map { |row| row[1] }
      assert_equal [nil,nil,:FAIRY],team.map(&:last)
    }
    assert_equal 5284,@player.money
    assert_equal :already_done,trainer(1)
    assert_equal 5284,@player.money
    refute G.blueberry_ending?(@global)
  end

  def test_loss_recovers_and_card_controls_terarium_without_setting_ending
    flags(true,true)
    invitation
    assert_equal :lacey_lost,trainer(2) { @player.party.each { |mon| mon.able=false } }
    assert_equal 100,@player.money
    assert_equal 1,@player.healed
    @bag.space=false
    assert_equal :pending_card,B.orient(**args(:terarium),bag:@bag,card_available:-> { true })
    refute travel(:from_plaza)
    @bag.space=true
    assert_equal :oriented,B.orient(**args(:terarium),bag:@bag,card_available:-> { true })
    @global,@bag=Marshal.load(Marshal.dump([@global,@bag]))
    assert_equal :already_done,B.orient(**args(:terarium),bag:@bag,card_available:-> { true })
    assert_equal [B::CARD],@bag.items
    assert travel(:from_plaza)
    assert travel(:home)
    assert_equal :travel,invitation
    assert_equal :oriented,B.phase(@global)
    assert_equal 101,B::A.current_state(@global)[:other]
    refute G.blueberry_ending?(@global)
  end
end
