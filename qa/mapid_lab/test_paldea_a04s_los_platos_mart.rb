require "minitest/autorun"
require_relative "paldea_a04s_los_platos_mart"
class PaldeaLosPlatosMartTest < Minitest::Test
  S=PaldeaLosPlatosMart
  def setup
    @rows=S.read_source(File.join(__dir__,"paldea_a04s_los_platos_mart_catalog.json"))
    @c=S::Context.new(owner:S::OWNER,map:S::MAP,pose:S::FRONT,regional_badges:[],was_action:true)
    @ledger=S::Ledger.new(version:1,wallet:{"money"=>1000,"LP"=>300},
       inventory:{"POTION"=>2,"ANOTHER"=>1},room:{"POTION"=>3},
       native_items:{"POTION"=>{"id"=>"POTION","sellable"=>true,"key_item"=>false,"consumable"=>true}})
  end
  def quote(count,coin="money")
    S.quote(@rows,@c,@ledger,"POTION",count,coin)
  end
  def test_original_25_entries_and_eight_local_badge_thresholds
    assert_equal([9,12,13,15,17,19,20,23,25],
                 (0..8).map { |n| @c.regional_badges=S::BADGES.reverse.first(n); S.visible(@rows,@c).length })
    @c.regional_badges=["CORTONDO"]
    assert_includes(S.visible(@rows,@c).map { |i| i["id"] },"GREATBALL")
    refute_includes(S.visible(@rows,@c).map { |i| i["id"] },"FULLRESTORE")
    ["KANTO", "VICTORYROAD", "TITAN"].each do |foreign|
      @c.regional_badges=[foreign]
      assert_empty(S.visible(@rows,@c))
    end
    @c.regional_badges=["CORTONDO","CORTONDO"]
    assert_empty(S.visible(@rows,@c))
  end
  def test_checkout_builds_atomic_deltas_for_each_currency_no_mutation_or_fallback
    money=S.confirm(@rows,@c,@ledger,quote(2),true)
    assert_equal(["money",400],money.payment)
    assert_equal(["POTION",2],money.received)
    assert_equal({"money"=>600,"LP"=>300},money.wallet)
    assert_equal({"POTION"=>4,"ANOTHER"=>1},money.inventory)
    lp=S.confirm(@rows,@c,@ledger,quote(1,"LP"),true)
    assert_equal(["LP",200],lp.payment)
    assert_equal({"money"=>1000,"LP"=>100},lp.wallet)
    assert_equal({"money"=>1000,"LP"=>300},@ledger.wallet)
    assert_equal({"POTION"=>2,"ANOTHER"=>1},@ledger.inventory)
    assert_nil(quote(2,"LP"))
    @ledger.wallet.delete("LP")
    assert_nil(quote(1,"LP"))
    refute_nil(quote(1))
  end
  def test_abandon_stale_version_same_version_changed_wallet_full_bag_or_donor_flags
    q=quote(2)
    assert_nil(S.confirm(@rows,@c,@ledger,q,false))
    @ledger.version=2
    assert_nil(S.confirm(@rows,@c,@ledger,q,true))
    @ledger.version=1
    @ledger.wallet["money"]=700
    assert_nil(S.confirm(@rows,@c,@ledger,q,true))
    @ledger.room["POTION"]=1
    assert_nil(quote(2))
    @ledger.native_items["POTION"]["key_item"]=true
    assert_nil(quote(1))
  end
  def test_refuses_other_counters_bad_event_or_bad_currency_or_bad_quantity
    assert_nil(quote(1,"BP"))
    assert_nil(quote(-1))
    assert_nil(quote(1.2))
    @c.pose=[27,11,8]
    assert_nil(quote(1))
    @c.pose=S::FRONT
    @c.was_action=false
    assert_nil(quote(1))
    @c.was_action=true
    @c.map=8002
    assert_nil(quote(1))
  end
end
