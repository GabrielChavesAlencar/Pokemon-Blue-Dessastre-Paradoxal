require "minitest/autorun"
require "json"
require_relative "paldea_a03_historical_first_partner"

class PaldeaA03HistoricalFirstPartnerTest < Minitest::Test
  C=PaldeaFirstPartnerFact

  def owner
    C::Owner.new(role:C::OWNER,map:C::MAP,scene:C::SCENE,phase: :initial_offer_pending,
                 native_event:Object.new)
  end

  def grant(o,a,species)
    C::PreparedGrant.new(attempt:a,event:o.native_event,species:species,
                         native_award:Object.new,destination: :starting_party)
  end

  def stage(s,species="QUAXLY")
    o=owner
    a=C.begin_attempt(s,o)
    choice=C.confirm_native_option(a,o,species)
    g=grant(o,a,species)
    [o,a,choice,g,C.stage(s,a,o,choice,g)]
  end

  def test_persists_exact_confirmed_original_choice_independent_of_team_or_curated_storage
    C::SPECIES.each do |p|
      old={"blue_story"=>{"another_region"=>["KANTO",206]},"preserve_me"=>"x"}
      o,a,choice,g,b=stage(old,p)
      assert_equal(:awaiting_atomic_native_commit,b.status)
      assert_same(g.native_award,b.prepared_native_grant)
      assert_equal(p,C.fact_species(b.campaign_state))
      assert_equal(p,C.fact_species(Marshal.load(Marshal.dump(b.campaign_state))))
      assert_equal(p,C.fact_species(JSON.parse(JSON.generate(b.campaign_state))))
      assert_equal(old,b.campaign_state.reject { |k,_| k==C::KEY })
      refute(old.key?(C::KEY))
      assert_nil(C.begin_attempt(b.campaign_state,o))
      assert_nil(C.stage(old,a,o,choice,g))
    end
  end

  def test_no_inference_from_party_boxes_legacy_or_dex
    wrong={"party"=>["QUAXLY", "SPRIGATITO"],"pokedex"=>["QUAXLY","FUECOCO"],
           "save_version"=>124,"legacy_starter"=>"FUECOCO"}
    assert_nil(C.fact_species(wrong))
    [nil,"FUECOCO",{"species"=>"FUECOCO"},{"schema"=>C::SCHEMA,"origin"=>"elsewhere","map"=>8000,
      "species"=>"FUECOCO"}].each do |invalid|
      assert_raises(ArgumentError){ C.fact_species(wrong.merge(C::KEY=>invalid)) }
    end
  end

  def test_wrong_source_cancel_wrong_award_and_replays_refuse_without_writes
    old={}
    bad=owner
    bad.map=8027 # house is not the confirmed choice outside Nemona's home
    assert_nil(C.begin_attempt(old,bad))
    bad=owner
    bad.phase=:rival_fight
    assert_nil(C.begin_attempt(old,bad))
    o=owner
    canceled=C.begin_attempt(old,o)
    assert_nil(C.confirm_native_option(canceled,o,nil))
    assert_nil(C.confirm_native_option(canceled,o,"QUAXLY"))
    a=C.begin_attempt(old,o)
    c=C.confirm_native_option(a,o,"SPRIGATITO")
    assert_nil(C.confirm_native_option(a,o,"FUECOCO"))
    assert_nil(C.stage(old,a,o,c,grant(o,a,"QUAXLY")))
    assert_nil(C.stage(old,a,o,c.dup,grant(o,a,"SPRIGATITO")))
    assert_nil(C.stage(old,a,o.dup,c,grant(o,a,"SPRIGATITO")))
    absent=grant(o,a,"SPRIGATITO")
    absent.native_award=nil
    assert_nil(C.stage(old,a,o,c,absent))
    assert_equal({},old)
    g=grant(o,a,"SPRIGATITO")
    o.native_event=Object.new
    assert_nil(C.stage(old,a,o,c,g))
  end

  def test_two_staged_drafts_require_authoritative_current_state_not_stale_persistence
    old={}
    o=owner
    a=C.begin_attempt(old,o)
    c=C.confirm_native_option(a,o,"SPRIGATITO")
    _,_,_,_,fast=stage(old,"QUAXLY")
    updated=fast.campaign_state
    assert_nil(C.stage(updated,a,o,c,grant(o,a,"SPRIGATITO")))
    assert_equal("QUAXLY",C.fact_species(updated))
    assert_equal({},old)
  end
end
