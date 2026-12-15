require_relative "test_paldea_kofu_quest"
require_relative "paldea_asado_titan"

class TestPaldeaAsado < Minitest::Test
  Q=PaldeaAsadoTitan
  Actor=Struct.new(:name,:x,:y)
  Map=Struct.new(:map_id,:events)
  def setup
    @world=Object.new
    @world.instance_variable_set(:@briefed,true)
    @seen=[]
    @edition=:Scarlet
    @heals=0
  end

  def act(role, result:1, share:true, map:8034, confuse:false, race:false)
    a=Actor.new(Q::LABELS.fetch(role),5,6)
    Q.run(global:@world,map:Map.new(map,{3=>a}),event:confuse ? a.dup : a,id:3,step:role,
          edition:@edition,battle:->(phase,row) {
            @seen<<[phase,*row]
            @world.instance_variable_set(Q::A::STORE,{"other"=>true}.freeze) if race
            result
          },feed:->(ride) { @seen<<ride; share },heal:-> { @heals+=1 })
  end

  def test_variant_order_reload_and_defeat
    assert_equal :wrong_owner,act(:first,map:8004)
    assert_equal :wrong_owner,act(:first,confuse:true)
    assert_equal :earlier_phase_required,act(:pursuit)
    refute Q.access?(@world)
    @world.instance_variable_set(:@briefed,false)
    assert_equal :briefing_required,act(:first)
    @world.instance_variable_set(:@briefed,true)
    assert_equal :unfinished,act(:first,result:0)
    assert_equal :lost_retry,act(:first,result:2)
    assert_equal 1,@heals
    refute Q.stage(@world)
    assert_equal :pursuit,act(:first)
    @world=Marshal.load(Marshal.dump(@world))
    assert_equal :already_done,act(:first)
    assert_equal :earlier_phase_required,act(:meal)
    assert_equal :lost_retry,act(:pursuit,result:2)
    refute Q.access?(@world)
    assert_equal :herba_room,act(:pursuit)
    assert Q.access?(@world)
    refute Q.glide_receipt?(@world)
    assert_equal :unfinished,act(:meal,share:false)
    assert_equal :complete,act(:meal)
    assert Q.glide_receipt?(@world)
    assert_equal :already_done,act(:meal)
    assert_equal :KORAIDON,@seen.last
    assert_equal :GREAT_TUSK,@seen[0][1]
    assert_equal 2,@heals
  end

  def test_violet_uses_iron_treads_scovillain_and_miraidon
    @edition=:Violet
    assert_equal :pursuit,act(:first)
    assert_equal :herba_room,act(:pursuit)
    assert_equal :complete,act(:meal)
    assert_equal [:pursuit,:IRON_TREADS,:QUARKDRIVE,[:RAPIDSPIN,:IRONHEAD,:KNOCKOFF,:STOMPINGTANTRUM],:MIRAIDON],@seen[1]
    assert_equal :MIRAIDON,@seen.last
    assert_equal [:SCOVILLAIN,:CHLOROPHYLL,[:FIREFANG,:RAZORLEAF,:SCARYFACE,:HEADBUTT]],Q::PARTNER
  end

  def test_refuses_unknown_edition_or_concurrent_state_change
    @edition=:Other
    assert_equal :bad_edition,act(:first)
    @edition=:Violet
    assert_equal :unfinished,act(:first,race:true)
    assert_nil Q.stage(@world)
    assert Q::A.current_state(@world)["other"]
  end
end
