# frozen_string_literal: true

require "minitest/autorun"
require_relative "alola_nebby_rescue"

class TestAlolaNebbyRescue < Minitest::Test
  Gate = AlolaFirstHauGate
  Rule = AlolaNebbyRescue

  def setup
    @owner, @edition = "scratch", "ULTRA_SUN"
    @starter = {"species"=>"ROWLET", "owner"=>@owner, "edition"=>@edition,
      "key"=>AlolaStarterTransaction::RECEIPT_KEY}
    @scene, @foe, @battle = Object.new, Object.new, Object.new
    @member = Object.new
  end

  def first_hau(decision)
    gate = Gate.new(owner:@owner,edition:@edition,starter_receipt:@starter)
    combat = Object.new
    assert_equal :accepted, gate.offer(position:Gate::APPROACH, facing:Gate::FACING, accepted:true, owned_actor:true)
    assert gate.witness_heal([[@member,1,10]],[[@member,10,10]])
    assert gate.witness_start(combat,Gate::TYPE,[gate.expected_party],true)
    assert gate.witness_callback(combat,decision,Gate::APPROACH)
    receipt = gate.witness_return(combat,decision,Gate::APPROACH,blackout:false)
    refute_nil receipt
    [gate, receipt]
  end

  def rule(gate, receipt)
    Rule.new(hau_gate:gate,hau_receipt:receipt,scene:@scene,owner:@owner,edition:@edition)
  end

  def heal(r, before=[[@member, 1, 10]])
    r.accept_lillie_heal(scene:@scene,site:Rule::SITE,actor: :LILLIE,before:before,after:[[@member,10,10]])
  end

  def ambush(r, profile=Rule::SPEAROW, gender=:female)
    r.start_spearow(scene:@scene,site:Rule::SITE,actor: :SPEAROW,battle:@battle,foe:@foe,profile:profile,gender:gender)
  end

  def witness(r, sig, actor, scene=@scene)
    r.observe(scene:scene,site:Rule::SITE,signal:sig,actor:actor)
  end

  def stone(r, after={POTION:2, SPARKLINGSTONE:1})
    r.stone_delivery(scene:@scene,site:Rule::SITE,actor: :LILLIE,before:{POTION:2},after:after)
  end

  def test_rejects_unissued_and_copied_receipt
    gate, receipt = first_hau(1)
    assert_equal :closed, rule(gate, nil).stage
    assert_equal :closed, rule(gate, receipt.dup).stage
  end

  def test_denies_another_campaign_even_with_a_real_receipt
    gate, receipt = first_hau(1)
    wrong_owner = Rule.new(hau_gate:gate,hau_receipt:receipt,scene:@scene,
      owner:"visitor",edition:@edition)
    wrong_edition = Rule.new(hau_gate:gate,hau_receipt:receipt,scene:@scene,
      owner:@owner,edition:"ULTRA_MOON")
    [wrong_owner,wrong_edition].each do |r|
      assert_equal :closed, r.stage
      refute heal(r)
      refute ambush(r)
    end
  end

  def test_owned_rescue_follows_either_hau_result
    [1,2].each do |decision|
      r = rule(*first_hau(decision))
      refute ambush(r)
      refute heal(r, [[Object.new,1,10]])
      assert heal(r)
      refute heal(r)
      refute ambush(r, [:SPEAROW,5,*Rule::SPEAROW.drop(2)])
      assert ambush(r, Rule::SPEAROW, decision == 1 ? :female : :male)
      refute r.battle_result(battle:Object.new,foe:@foe,callback:1,returned:1,defeated:true)
      refute r.battle_result(battle:@battle,foe:Object.new,callback:1,returned:1,defeated:true)
      assert r.battle_result(battle:@battle,foe:@foe,callback:1,returned:1,defeated:true)
      refute witness(r,:collapse,:NEBBY)
      refute witness(r,:shake_1,:BRIDGE,Object.new)
      refute stone(r)
      Rule::SEQUENCE.each { |signal, actor| assert witness(r,signal,actor) }
      refute stone(r,{POTION:1, SPARKLINGSTONE:1})
      refute stone(r,{POTION:2, SPARKLINGSTONE:2})
      assert stone(r)
      refute stone(r)
      refute r.iki_handoff(scene:@scene,site:Rule::SITE,actor: :LILLIE,listener: :HALA)
      assert r.iki_handoff(scene:@scene,site:Rule::IKI,actor: :LILLIE,listener: :HALA)
      refute r.iki_handoff(scene:@scene,site:Rule::IKI,actor: :LILLIE,listener: :HALA)
      assert_equal :complete, r.stage
    end
  end

  def test_primary_entry_needs_same_native_journey_winner_and_owned_actor
    _, win=first_hau(1)
    _, loss=first_hau(2)
    params={trainer:123,journey:{"trainer"=>123,"owner"=>@owner,"edition"=>@edition},
      gift:@starter,win:Marshal.load(Marshal.dump(win)),scene:@scene,
      position:Rule::PRIMARY_APPROACH,facing:8,owned_actor:true}
    [
      {win:nil}, {win:loss}, {win:win.merge("key"=>"other")}, {win:win.merge("starter"=>"LITTEN")},
      {trainer:456}, {journey:params[:journey].merge("edition"=>"ULTRA_MOON")}, {gift:nil},
      {owned_actor:false}, {owned_actor:1}, {scene:nil}, {position:[6029,*Rule::PRIMARY_APPROACH[1..]]},
      {position:Rule::PRIMARY_TRIGGER}, {facing:6}
    ].each do |changes|
      assert_nil Rule.open_primary(**params.merge(changes)),changes.inspect
    end
    r=Rule.open_primary(**params)
    assert_equal :approach,r.stage
    refute stone(r)
    refute r.iki_handoff(scene:@scene,site:Rule::IKI,actor: :LILLIE,listener: :HALA)
    assert heal(r)
    assert ambush(r)
  end

  def test_no_progress_from_negative_or_inconsistent_decisions
    [[2,2,false],[3,3,false],[4,4,false],[nil,nil,false],[1,2,true],[1,1,false]].each do |cb,rt,defeat|
      r = rule(*first_hau(1))
      assert heal(r)
      assert ambush(r)
      refute r.battle_result(battle:@battle,foe:@foe,callback:cb,returned:rt,defeated:defeat)
      assert_equal :unresolved, r.stage
      refute witness(r,:shake_1,:BRIDGE)
      refute stone(r)
    end
  end
end
