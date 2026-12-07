# frozen_string_literal: true
require "minitest/autorun"
require_relative "alola_school_progress"

class TestAlolaSchoolProgress < Minitest::Test
  School = AlolaSchoolProgress
  def setup
    @actors = School::ACTORS.to_h { |id| [id,Object.new] }
  end

  def build(starter="ROWLET", prior:nil, owner:"scratch", edition:"ULTRA_SUN")
    receipt = {"species"=>starter,"edition"=>"ULTRA_SUN","owner"=>"scratch",
      "key"=>AlolaStarterTransaction::RECEIPT_KEY}
    School.new(owner:owner,edition:edition,starter_receipt:receipt,actors:@actors,prior:prior)
  end

  def win(rule, student)
    battle, foe = Object.new, Object.new
    roster = rule.expected(student)
    refute_nil roster
    refute rule.start(student:student,actor:Object.new,battle:battle,foe:foe,roster:roster)
    assert rule.start(student:student,actor:@actors.fetch(student),battle:battle,foe:foe,roster:roster)
    assert_equal :unowned, rule.finish(battle:Object.new,foe:foe,callback:1,returned:1,defeated:true)
    assert_equal :recorded, rule.finish(battle:battle,foe:foe,callback:1,returned:1,defeated:true)
    assert_equal :unowned, rule.finish(battle:battle,foe:foe,callback:1,returned:1,defeated:true)
    assert_nil rule.expected(student)
  end

  def test_four_students_and_three_emily_variants
    School::COUNTER.each do |starter, counter|
      rule = build(starter)
      assert_nil rule.expected(:joseph)
      assert_nil rule.expected(:emily)
      assert_equal [:GRIMER,1,7,nil], rule.expected(:joey)
      assert_equal [:METAPOD,0,7,:ORANBERRY], rule.expected(:mia)
      [:mia,:hiromi,:joey].each { |id| win(rule,id) }
      assert_nil rule.expected(:emily)
      win(rule,:joseph)
      assert_equal [counter,10], rule.expected(:emily)
      win(rule,:emily)
      assert_equal %w[mia hiromi joey joseph emily], rule.checkpoint["wins"]
    end
  end

  def test_loss_cannot_unlock_and_retry_needs_a_fresh_attempt
    rule = build
    battle, foe = Object.new, Object.new
    refute rule.start(student: :joey,actor:@actors[:joey],battle:battle,foe:foe,roster:[:GRIMER,0,7,nil])
    assert rule.start(student: :joey,actor:@actors[:joey],battle:battle,foe:foe,roster:rule.expected(:joey))
    assert_equal :retry, rule.finish(battle:battle,foe:foe,callback:2,returned:2,defeated:false)
    refute rule.start(student: :joey,actor:@actors[:joey],battle:battle,foe:foe,roster:rule.expected(:joey))
    assert_empty rule.checkpoint["wins"]
    assert_nil rule.expected(:joseph)
    win(rule,:joey)
  end

  def test_reload_does_not_fabricate_wins_or_change_the_original_starter
    rule = build("POPPLIO")
    [:mia,:joey].each { |id| win(rule,id) }
    saved = Marshal.load(Marshal.dump(rule.checkpoint))
    reopened = build("POPPLIO",prior:saved)
    assert_nil reopened.expected(:joseph)
    assert_nil reopened.expected(:joey)
    assert_nil build("ROWLET",prior:saved).checkpoint
    assert_nil build("POPPLIO",prior:saved.merge("wins"=>%w[joseph mia joey])).checkpoint
    assert_nil build("POPPLIO",prior:saved.merge("wins"=>%w[mia mia])).checkpoint
    assert_nil build("POPPLIO",prior:saved,owner:"visitor").checkpoint
    assert_nil build("POPPLIO",prior:saved,edition:"ULTRA_MOON").checkpoint
    win(reopened,:hiromi)
    win(reopened,:joseph)
    assert_equal [:ROWLET,10], reopened.expected(:emily)
  end
end
