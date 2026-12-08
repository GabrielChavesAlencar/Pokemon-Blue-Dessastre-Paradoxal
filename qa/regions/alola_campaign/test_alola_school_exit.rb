# frozen_string_literal: true
require "minitest/autorun"
require_relative "alola_school_exit"

class TestAlolaSchoolExit < Minitest::Test
  Progress = AlolaSchoolProgress
  ExitRule = AlolaSchoolExit

  def setup
    @school_actors = Progress::ACTORS.to_h { |id| [id,Object.new] }
    @actors = ExitRule::ACTORS.to_h { |id| [id,Object.new] }
    @actors[:emily] = @school_actors.fetch(:emily)
    @school = Progress.new(owner:"test",edition:"ULTRA_MOON",actors:@school_actors,
      starter_receipt:{"species"=>"LITTEN","key"=>AlolaStarterTransaction::RECEIPT_KEY,
                       "owner"=>"test","edition"=>"ULTRA_MOON"})
  end

  def complete_school
    [:joey,:mia,:hiromi,:joseph,:emily].each do |id|
      battle, foe=Object.new,Object.new
      assert @school.start(student:id,actor:@school_actors[id],battle:battle,foe:foe,roster:@school.expected(id))
      assert_equal :recorded,@school.finish(battle:battle,foe:foe,callback:1,returned:1,defeated:true)
    end
  end

  def exit_rule(prior=nil, owner="test")
    ExitRule.new(school:@school,owner:owner,edition:"ULTRA_MOON",actors:@actors,prior:prior)
  end

  def prize(rule,before,after,actor=@actors[:emily],scene=:school_upstairs)
    rule.accept_prize(actor:actor,scene:scene,before:before,after:after)
  end

  def advance(rule,signal,actor,scene)
    rule.advance(signal:signal,actor:actor,scene:scene)
  end

  def test_no_advance_after_unfinished_school
    r=exit_rule
    assert_equal :closed,r.stage
    assert_nil r.checkpoint
    refute r.enter_hauoli?
    refute prize(r,{},{GREATBALL:5})
  end

  def test_bag_delta_and_order_are_exact
    complete_school
    r=exit_rule
    before={GREATBALL:2,POTION:1}.freeze
    refute prize(r,before,{GREATBALL:7})
    refute prize(r,before,{GREATBALL:6,POTION:1})
    refute prize(r,before,{GREATBALL:7,POTION:1},Object.new)
    refute prize(r,before,{GREATBALL:7,POTION:1},@actors[:emily],:school_yard)
    assert prize(r,before,{GREATBALL:7,POTION:1})
    refute prize(r,before,{GREATBALL:7,POTION:1})
    refute advance(r,:tauros_cleared,@actors[:tauros],:hauoli_approach)
    refute r.enter_hauoli?
    ExitRule::ORDER.each do |signal,name,scene|
      refute advance(r,signal,Object.new,scene)
      refute advance(r,signal,@actors[name],:other_region)
      assert advance(r,signal,@actors[name],scene)
      refute advance(r,signal,@actors[name],scene)
    end
    assert r.enter_hauoli?
  end

  def test_reload_does_not_grant_a_second_prize_or_accept_foreign_receipt
    complete_school
    r=exit_rule
    assert prize(r,{POTION:2},{POTION:2,GREATBALL:5})
    packet=Marshal.load(Marshal.dump(r.checkpoint))
    resumed=exit_rule(packet)
    assert_equal :ilima_intro,resumed.stage
    refute resumed.enter_hauoli?
    refute prize(resumed,{GREATBALL:5},{GREATBALL:10})
    assert_equal :closed,exit_rule(packet,"visitor").stage
    assert_equal :closed,exit_rule(packet.merge("stage"=>"ride_pager")).stage
  end
end
