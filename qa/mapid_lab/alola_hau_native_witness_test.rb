require "minitest/autorun"
require_relative "alola_hau_native_witness"

class TestAP06dWitness < Minitest::Test
  def test_win_and_loss_only_with_complete_in_order_sequence
    [1,2].each do |decision|
      w=AlolaHauNativeWitness::Contract.new
      b=Object.new
      w.started(b,true)
      w.command(b)
      w.graphical_end(b,decision,decision)
      w.callback(decision,true)
      assert_equal decision,w.returned(decision)
      assert_equal :proved,w.phase
      assert_raises(RuntimeError) { w.returned(decision) }
    end
  end

  def test_bare_win_and_wrong_instance_rejected
    w=AlolaHauNativeWitness::Contract.new
    assert_raises(RuntimeError) { w.returned(1) }
    b=Object.new
    w.started(b,true)
    assert_raises(RuntimeError) { w.command(Object.new) }
    assert_raises(RuntimeError) { w.graphical_end(b,1,1) }
  end

  def test_missing_no_blackout_policy_and_boolean_rejected
    w=AlolaHauNativeWitness::Contract.new
    b=Object.new
    w.started(b,true)
    w.command(b)
    w.graphical_end(b,2,2)
    assert_raises(RuntimeError) { w.callback(2,false) }
    w.callback(2,true)
    assert_raises(RuntimeError) { w.returned(false) }
  end

  def test_witness_for_other_fight_and_draw_fail_closed
    w=AlolaHauNativeWitness::Contract.new
    b=Object.new
    w.started(b,true)
    w.command(b)
    assert_raises(RuntimeError) { w.graphical_end(Object.new,1,1) }
    assert_raises(RuntimeError) { w.graphical_end(b,5,5) }
  end
end
