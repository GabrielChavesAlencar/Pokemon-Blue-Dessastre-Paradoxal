# frozen_string_literal: true
require 'minitest/autorun'
require_relative 'opening'

class OpeningTest < Minitest::Test
  def setup
    @o = Hisui::Opening.new
  end

  def practice
    %i[wake meet_laventon recover_arc_phone begin_practice].each { |e| @o.advance(e) }
  end

  def complete_practice(order = Hisui::Opening::STARTERS)
    assert_equal :practice_catch, @o.throw(order[0], hit: true)
    assert_equal :practice_catch, @o.throw(order[1], hit: true)
    assert_equal :escaped, @o.throw(order[2], hit: true)
    assert_equal :tutorial_complete, @o.throw(order[2], hit: true)
  end

  def reach_choice
    practice
    complete_practice
    %i[enter_jubilife visit_wallflower enter_quarters rest report_to_cyllene speak_to_laventon].each do |e|
      @o.advance(e)
    end
  end

  def test_prologue_order_and_phone
    assert_equal :prelude_beach, @o.snapshot[:location]
    assert_raises(ArgumentError) { @o.advance(:meet_laventon) }
    assert_raises(ArgumentError) { @o.advance(nil) }
    refute @o.advance(:wake)[:arc_phone]
    refute @o.advance(:meet_laventon)[:arc_phone]
    assert @o.advance(:recover_arc_phone)[:arc_phone]
    assert_equal :practice_field, @o.advance(:begin_practice)[:location]
    assert_equal 50, @o.snapshot[:practice_balls]
  end

  def test_last_target_depends_on_order_and_loans_are_returned
    practice
    complete_practice(%i[oshawott rowlet cyndaquil])
    s = @o.snapshot
    assert_equal :practice_complete, s[:phase]
    assert_equal :cyndaquil, s[:practice_escaped_once]
    assert_empty s[:practice_captures]
    assert_equal 0, s[:practice_balls]
    assert_nil s[:starter]
    assert_equal :jubilife_seaside_gate, @o.advance(:enter_jubilife)[:location]
  end

  def test_all_six_practice_orders
    Hisui::Opening::STARTERS.permutation.each do |order|
      @o = Hisui::Opening.new
      practice
      complete_practice(order)
      assert_equal order.last, @o.snapshot[:practice_escaped_once]
    end
  end

  def test_exhausted_loans_and_refill
    practice
    assert_raises(ArgumentError) { @o.ask_laventon_for_balls }
    50.times { assert_equal :miss, @o.throw(:rowlet, hit: false) }
    assert_raises(ArgumentError) { @o.throw(:rowlet, hit: true) }
    assert_equal 10, @o.ask_laventon_for_balls[:practice_balls]
    complete_practice
    assert_equal 0, @o.snapshot[:practice_balls]
    assert_raises(ArgumentError) { @o.ask_laventon_for_balls }
  end

  def test_invalid_actions_and_snapshots_cannot_mutate_rules
    practice
    assert_raises(ArgumentError) { @o.advance(:enter_jubilife) }
    assert_raises(ArgumentError) { @o.choose_starter(:rowlet) }
    assert_raises(ArgumentError) { @o.throw(:pikachu, hit: true) }
    assert_raises(ArgumentError) { @o.throw(:rowlet, hit: 'yes') }
    assert_equal 50, @o.snapshot[:practice_balls]
    assert_equal :practice_catch, @o.throw(:rowlet, hit: true)
    assert_raises(ArgumentError) { @o.throw(:rowlet, hit: true) }
    assert_raises(FrozenError) { @o.snapshot[:practice_captures] << :oshawott }
    assert_raises(FrozenError) { @o.snapshot[:starter] = :cyndaquil }
    assert_equal [:rowlet], @o.snapshot[:practice_captures]
    assert_equal 49, @o.snapshot[:practice_balls]
  end

  def test_wallflower_lodging_and_morning_are_distinct
    practice
    complete_practice
    @o.advance(:enter_jubilife)
    assert_raises(ArgumentError) { @o.advance(:enter_quarters) }
    assert_equal :wallflower, @o.advance(:visit_wallflower)[:location]
    assert_equal :your_quarters, @o.advance(:enter_quarters)[:location]
    assert_raises(ArgumentError) { @o.advance(:report_to_cyllene) }
    assert_equal :morning, @o.advance(:rest)[:phase]
    assert_equal :galaxy_hall, @o.advance(:report_to_cyllene)[:location]
    assert_equal :starter_choice, @o.advance(:speak_to_laventon)[:phase]
  end

  def test_each_permanent_choice_and_expedition_stays_off
    Hisui::Opening::STARTERS.each do |species|
      @o = Hisui::Opening.new
      reach_choice
      assert_raises(ArgumentError) { @o.choose_starter(:missingno) }
      s = @o.choose_starter(species)
      assert_equal species, s[:starter]
      assert_equal :starter_chosen, s[:phase]
      refute s[:expedition_enabled]
      assert_raises(ArgumentError) { @o.choose_starter(:rowlet) }
      assert_raises(ArgumentError) { @o.advance(:leave_for_fieldlands) }
      assert_equal species, @o.snapshot[:starter]
    end
  end
end
