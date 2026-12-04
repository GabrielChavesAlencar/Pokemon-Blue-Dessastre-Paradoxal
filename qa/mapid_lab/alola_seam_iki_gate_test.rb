require "minitest/autorun"
require "json"
require_relative "alola_hau_native_witness"
require_relative "alola_hau_scaler_exemption"
require_relative "alola_seam_iki_gate"

class TestAlolaIkiSeamGate < Minitest::Test
  Gate=AlolaIkiSeamGate
  Scope=AlolaFirstHauRoster
  Map=Struct.new(:map_id,:events)
  Player=Struct.new(:x,:y)
  Event=Struct.new(:id,:x,:y,:character_name,:trigger,:list)
  Command=Struct.new(:code,:parameters)
  Interpreter=Struct.new(:running, :get_self) { def running?; running; end }

  def setup
    @gate=Gate::Proof.new
    @witness=AlolaHauNativeWitness::Contract.new
    @battle=Object.new
    @ev=Event.new(2,8,5,"NPC_USUM_Hau",0,[Command.new(355,[Scope::CALLBACK]),Command.new(0,[])])
    @map=Map.new(6010,{2=>@ev})
    @player=Player.new(7,5)
    @int=Interpreter.new(true,@ev)
    @attempt=Scope::Attempt.new(match:Scope::MATCH,edition: :ULTRA_SUN,starter: :ROWLET,
      status: :first_rival_pending,receipt:nil,accepted:true,owner_event:@ev,used:true)
    @ctx=Scope::Context.new(map:@map,player:@player,interpreter:@int,event:@ev,
      attempt:@attempt,trainer:nil,battle:@battle,layers:[:story,:campaign])
  end

  def bind(ctx=@ctx,battle=@battle)
    @witness.started(@battle,true)
    Thread.current[Scope::STATE_KEY]=ctx
    @gate.bind!(@witness,battle)
  ensure
    Thread.current[Scope::STATE_KEY]=nil
  end

  def finish_engine(raw)
    @witness.command(@battle)
    @witness.graphical_end(@battle,raw,raw)
    @witness.callback(raw,true)
    @witness.returned(raw)
  end

  def travel!
    assert_raises(Gate::Refused) { @gate.departure!([6028,13,1],8) }
    assert_raises(Gate::Refused) { @gate.departure!([6000,14,24],2) }
    p=@gate.departure!([6010,7,2],8)
    assert_equal [[6010,7,1],[6010,7,0],[6000,14,24],8],p[1..]
    assert_raises(Gate::Refused) { @gate.departure!([6010,7,2],8) }
    @gate.arrival!([6010,7,1],[6000,14,24],8)
    p=@gate.departure!([6000,14,24],2)
    assert_equal [[6000,14,25],[6000,14,26],[6010,7,2],2],p[1..]
    @gate.arrival!([6000,14,25],[6010,7,2],2)
    assert_equal :complete,@gate.stage
    assert_raises(Gate::Refused) { @gate.departure!([6010,7,2],8) }
    @gate.invalidate!
    assert_equal :closed,@gate.stage
  end

  def test_native_ordered_win_allows_one_roundtrip
    bind
    finish_engine(1)
    @gate.authorize!(@witness,@attempt)
    assert_equal 1,@gate.decision
    travel!
  end

  def test_native_ordered_loss_also_allows_one_roundtrip
    bind
    finish_engine(2)
    @gate.authorize!(@witness,@attempt)
    assert_equal 2,@gate.decision
    travel!
  end

  def test_witnessed_wrong_landing_closes_instead_of_allowing_replay
    bind
    finish_engine(1)
    @gate.authorize!(@witness,@attempt)
    @gate.departure!([6010,7,2],8)
    assert_raises(Gate::Refused) { @gate.arrival!([6010,7,1],[6028,14,24],8) }
    assert_equal :closed,@gate.stage
    assert_raises(Gate::Refused) { @gate.arrival!([6010,7,1],[6000,14,24],8) }
    assert_raises(Gate::Refused) { @gate.authorize!(@witness,@attempt) }
  end

  def test_decline_empty_and_out_of_context_stay_sealed
    @attempt.accepted=false
    assert_raises(Gate::Refused) { bind }
    assert_raises(Gate::Refused) { @gate.authorize!(@witness,@attempt) }
    assert_raises(Gate::Refused) { @gate.departure!([6010,7,2],8) }
    assert_equal :sealed,@gate.stage
  end

  def test_same_numbers_wrong_actor_stay_sealed
    @map.events[2]=@ev.dup
    assert_raises(Gate::Refused) { bind }
    assert_equal :sealed,@gate.stage
  end

  def test_unowned_battle_or_missing_layer_stay_sealed
    assert_raises(Gate::Refused) { bind(@ctx,Object.new) }
    @witness=AlolaHauNativeWitness::Contract.new
    @ctx.layers=[:campaign]
    assert_raises(Gate::Refused) { bind }
    assert_equal :sealed,@gate.stage
  end

  def test_live_context_rejects_a_witness_bound_to_another_battle
    @witness.started(Object.new,true)
    Thread.current[Scope::STATE_KEY]=@ctx
    assert_raises(Gate::Refused) { @gate.bind!(@witness,@battle) }
    assert_equal :sealed,@gate.stage
  ensure
    Thread.current[Scope::STATE_KEY]=nil
  end

  def test_exact_original_caps_and_inward_arrival_from_ap06a
    original=JSON.parse(File.read(File.join(__dir__,"alola_route_link_capsule.json")))
    assert_equal 0,original.fetch("enabled_links")
    original.fetch("claims").each do |row|
      leg=(row.fetch("source_id")==6010 ? Gate::Proof::OUTBOUND : Gate::Proof::RETURN)
      assert_equal [row.fetch("source_id"),*row.fetch("touch")],leg[1]
      assert_equal [row.fetch("source_id"),*row.fetch("outside")],leg[2]
      assert_equal [row.fetch("destination_id"),*row.fetch("landing")],leg[3]
      assert_equal row.fetch("facing"),leg[4]
    end
  end

  def test_unproven_and_replaced_witness_cannot_authorize
    bind
    assert_raises(Gate::Refused) { @gate.authorize!(@witness,@attempt) }
    finish_engine(1)
    assert_raises(Gate::Refused) { @gate.authorize!(@witness.dup,@attempt) }
    assert_raises(Gate::Refused) { @gate.authorize!(@witness,@attempt.dup) }
    @int.running=false
    assert_raises(Gate::Refused) { @gate.authorize!(@witness,@attempt) }
    @int.running=true
    @gate.authorize!(@witness,@attempt)
    assert_raises(Gate::Refused) { @gate.authorize!(@witness,@attempt) }
  end
end
