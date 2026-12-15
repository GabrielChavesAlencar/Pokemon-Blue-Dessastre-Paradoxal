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

BLUE_PALDEA_KITAKAMI_SIGNS={
    kieran:[8063,[16,18],"Kieran Mossui"],
    mossui_apple:[8063,[2,12],"Mossui toward Apple Hills"],
    loyalty_sign:[8075,[13,9],"Loyalty Plaza sign"],
    mossui_reveler:[8063,[25,16],"Mossui toward Reveler's Road"],
    hall_sign:[8073,[7,9],"Kitakami Hall sign"],
}.freeze

require_relative "paldea_expansion_gate"
require_relative "paldea_kitakami_visit"
require_relative "paldea_mossui_opening"
require_relative "paldea_mossui_runtime"
require_relative "paldea_mossui_study"
require_relative "paldea_kitakami_signs"

class KitakamiSignsTest < Minitest::Test
  K=PaldeaKitakamiSigns
  S=PaldeaMossuiStudy
  G=PaldeaExpansionGate
  Map=Struct.new(:map_id,:events)
  Point=Struct.new(:x,:y)
  Actor=Struct.new(:name)
  Mon=Struct.new(:able) do
    def able?; able; end
  end
  Player=Struct.new(:money,:party,:healed) do
    def heal_party; self.healed+=1; party.each { |mon| mon.able=true }; end
  end
  Bag=Struct.new(:items) do
    def has?(item); items.include?(item); end
  end

  def setup
    @global=Object.new
    @bag=Bag.new([S::ITEM])
    @player=Player.new(100,[Mon.new(true)],0)
    flags(false)
  end

  def flags(after,study=:briefed)
    @global.instance_variable_set(K::A::STORE,{
      announced:true,K::S::V::STATE=>:sent_to_mossui,K::M::STATE=>:won,G::BASE_ENDING=>after,
      S::STATE=>study,other:101,
    }.freeze)
  end

  def args(key)
    mid,xy,label=BLUE_PALDEA_KITAKAMI_SIGNS.fetch(key)
    ev=Actor.new(label)
    {global:@global,map:Map.new(mid,{1=>ev}),event:ev,id:1,hero:Point.new(*xy),bag:@bag}
  end

  def duel(won,**changes,&block)
    K.challenge(**args(:kieran).merge(changes),player:@player,battle:->(profile,roster) { block&.call(profile,roster); won })
  end

  def photo(key,choice=true,**changes)
    K.photo(key,**args(key).merge(changes),capture:->(_) { choice },still_here:-> { true })
  end

  def go(which)
    K.transfer?(which,**args(which))
  end

  def test_kieran_and_both_checkpoints_fail_closed
    flags(false,:rested)
    assert_equal :locked,duel(1)
    refute go(:mossui_apple)
    assert_equal :locked,photo(:loyalty_sign)
    flags(false)
    assert_equal :wrong_owner,duel(1,id:2)
    assert_equal :unfinished,duel(nil)
    refute K.duel?(@global)
    assert_equal :won,duel(1) { |mode,team|
      assert_equal :before,mode
      assert_equal [:SENTRET,:YANMA],team.map(&:first)
      assert_equal [12,12],team.map { |record| record[1] }
    }
    assert_equal :already_done,duel(1)
    assert_equal 628,@player.money
    assert go(:mossui_apple)
    refute go(:mossui_reveler)
    assert_equal :out_of_order,photo(:hall_sign)
    assert_equal :declined,photo(:loyalty_sign,false)
    refute go(:mossui_reveler)
    assert_equal :recorded,photo(:loyalty_sign)
    assert_equal :already_done,photo(:loyalty_sign)
    assert go(:mossui_reveler)
    assert_equal :recorded,photo(:hall_sign)
    @global,@bag=Marshal.load(Marshal.dump([@global,@bag]))
    assert_equal K::ORDER,K.photos(@global)
    assert_equal 101,K::A.current_state(@global)[:other]
    refute G.kitakami_ending?(@global)
    refute G.blueberry_story?(@global)
  end

  def test_postgame_loss_is_recoverable_and_photography_needs_the_item
    flags(true)
    assert_equal :lost,duel(2) { |mode,team|
      assert_equal :after,mode
      assert_equal [59,60],team.map { |record| record[1] }
      @player.party.first.able=false
    }
    assert_equal 100,@player.money
    assert_equal 1,@player.healed
    assert go(:mossui_apple)
    assert_equal :wrong_owner,photo(:loyalty_sign, true,hero:Point.new(13,8))
    @bag.items.clear
    assert_equal :locked,photo(:loyalty_sign)
    @bag.items<<S::ITEM
    assert_equal :recorded,photo(:loyalty_sign)
  end
end
