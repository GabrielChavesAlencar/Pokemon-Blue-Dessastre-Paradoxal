# frozen_string_literal: true
require "minitest/autorun"
module PaldeaTreasureHunt
  module A
    STORE=:@state
    def self.current_state(world); world.instance_variable_get(STORE) || {}; end
  end
  module F
    def self.owner?(map,event,id,name); map.events[id].equal?(event) && event.name==name; end
  end
  def self.briefed?(world); A.current_state(world)[:briefed]==true; end
end
module PaldeaKlawfNative
  def self.edition(world); PaldeaTreasureHunt::A.current_state(world)[:edition]; end
end
module PaldeaKlawfTrial
  def self.dash_unlocked?(world); PaldeaTreasureHunt::A.current_state(world)[:klawf]==true; end
end
module PaldeaAsadoTitan
  def self.glide_receipt?(world); PaldeaTreasureHunt::A.current_state(world)[:asado]==true; end
end
require_relative "paldea_area_zero_story_gate"
require_relative "paldea_legends_trail"

class LegendsTrailTest < Minitest::Test
  P=PaldeaLegendsTrail
  G=PaldeaAreaZeroStoryGate
  MapStub=Struct.new(:map_id,:events)
  EventStub=Struct.new(:name,:x,:y)
  HeroStub=Struct.new(:x,:y,:direction)
  PlayerStub=Struct.new(:money)
  ROLES=P::PHASES.flat_map { |q,s| (s+%i[den_in den_out]).map { |k| [q,k,P::OWNER.fetch(q)] } }+
        %i[coast_launch island_launch].map { |k| [:dragon,k,8036] }+
        %i[enter leave lab duel].map { |k| [:story,k,P::OWNER.fetch(P::EXTRA.fetch(k))] }
  ROWS=ROLES.each_with_index.map { |(q,k,m),i| [q,k,m,i+1,"Paldea: Legends #{q} #{k}",5+i,2,5+i,3] }
  P.bind!(ROWS)

  def setup
    @world=Object.new
    @world.instance_variable_set(:@state,{briefed:true,edition: :Scarlet}.freeze)
    @losses=0
  end

  def state
    PaldeaTreasureHunt::A.current_state(@world)
  end

  def fixtures(q,step)
    _,_,mid,id,name,x,y,sx,sy=ROWS.find { |r| r[0,2]==[q,step] }
    event=EventStub.new(name,x,y)
    [MapStub.new(mid,{id=>event}),event,id,HeroStub.new(sx,sy,8)]
  end

  def context(q,step)
    map,event,id,hero=fixtures(q,step)
    {global:@world,map:map,event:event,id:id,hero:hero}
  end

  def attempt(q,step,result:1,confirm:true,**overrides)
    P.run(**context(q,step).merge(overrides),quest:q,step:step,
      battle:->(qid,actual_step) { assert_equal [q,step],[qid,actual_step]; result },
      feed:->(qid,edition) { assert_equal q,qid; assert_includes [:Scarlet,:Violet],edition; confirm },
      narrate:->(note) { refute_empty note; confirm },heal:-> { @losses+=1 })
  end

  def finish(q)
    P::PHASES[q].each do |s|
      assert_equal(s==:meal ? :titan_complete : :advanced,attempt(q,s))
    end
  end

  def prime
    finish(:sky)
    finish(:steel)
    finish(:dragon)
    @world.instance_variable_set(:@state,state.merge(klawf:true,asado:true).freeze)
  end

  def test_rematch_loss_and_meal_do_not_unlock_swimming_until_success
    assert_equal :phase_locked,attempt(:sky,:rematch)
    assert_equal :lost_retry,attempt(:sky,:first,result:2)
    assert_equal 1,@losses
    assert_equal 0,P.cursor(@world,:sky)
    assert_equal :unfinished,attempt(:sky,:first,result:true)
    assert_equal :advanced,attempt(:sky,:first)
    refute P.gate_owned(:sky,:den_in,**context(:sky,:den_in))
    assert_equal :advanced,attempt(:sky,:rematch)
    assert P.gate_owned(:sky,:den_in,**context(:sky,:den_in))
    refute P.swim_receipt?(@world)
    assert_equal :unfinished,attempt(:sky,:meal,confirm:false)
    assert_equal :titan_complete,attempt(:sky,:meal)
    assert_equal :phase_locked,attempt(:sky,:meal)
    assert P.swim_receipt?(@world)
    assert P.gate_owned(:sky,:den_out,**context(:sky,:den_out))
  end

  def test_orthworm_chase_and_both_dragon_bosses_are_separate
    assert_equal :phase_locked,attempt(:dragon,:bait)
    assert_equal :phase_locked,attempt(:steel,:first)
    assert_equal :advanced,attempt(:steel,:trace1)
    assert_equal :phase_locked,attempt(:steel,:first)
    assert_equal :advanced,attempt(:steel,:trace2)
    assert_equal :advanced,attempt(:steel,:first)
    assert_equal :phase_locked,attempt(:steel,:rematch)
    finish(:sky)
    assert_equal :advanced,attempt(:dragon,:bait)
    assert_equal :advanced,attempt(:dragon,:first)
    assert_equal :advanced,attempt(:dragon,:rematch)
    refute P.gate_owned(:dragon,:den_in,**context(:dragon,:den_in))
    assert_equal :lost_retry,attempt(:dragon,:tatsugiri,result:2)
    refute P.titan_receipt?(@world,:dragon)
    assert_equal :advanced,attempt(:dragon,:tatsugiri)
    assert P.gate_owned(:dragon,:den_in,**context(:dragon,:den_in))
    refute P.titan_receipt?(@world,:dragon)
    assert_equal :titan_complete,attempt(:dragon,:meal)
  end

  def test_native_owner_position_and_wrong_actor_are_required
    ctx=context(:sky,:first)
    ctx[:hero].direction=4
    assert_equal :wrong_owner,attempt(:sky,:first,**ctx)
    assert_equal :wrong_owner,attempt(:sky,:first,event:context(:sky,:first)[:event].dup)
    assert_empty state.keys.grep(/paldea.*v1/)
  end

  def test_arven_gate_uses_distinct_final_earned_receipt
    player=PlayerStub.new(50)
    hit=->(team) { assert_equal %i[GREEDENT CLOYSTER SCOVILLAIN TOEDSCRUEL GARGANACL MABOSSTIFF],team.map(&:first)
                  assert_equal [58,59,60,61,62,63],team.map { |p| p[1] }
                  assert_equal :DARK,team.last[5]
                  1 }
    done=-> { true }
    heal=-> { @losses+=1 }
    assert_equal :titans_missing,P.finale(**context(:story,:duel),player:player,battle:hit,scene:done,heal:heal)
    prime
    assert_equal P::FINAL,G::ARCS.fetch(:path_of_legends)
    assert P.gate_owned(:story,:enter,**context(:story,:enter))
    assert_equal :lab_required,P.finale(**context(:story,:duel),player:player,battle:hit,scene:done,heal:heal)
    assert_equal :lab_seen,P.lab_visit(**context(:story,:lab),scene:->(edition){edition=="Scarlet"})
    assert_equal :lost_retry,P.finale(**context(:story,:duel),player:player,battle:->(_){2},scene:done,heal:heal)
    refute state[P::FINAL]
    assert_equal 50,player.money
    assert_equal :final_won,P.finale(**context(:story,:duel),player:player,battle:hit,scene:done,heal:heal)
    assert_equal 12_650,player.money
    assert_equal true,state[P::FINAL]
    refute G.available?(@world) # Winning only Legends never unlocks Zero Gate.
    assert_equal :already_won,P.finale(**context(:story,:duel),player:player,battle:hit,scene:done,heal:heal)
    assert_equal 12_650,player.money
  end
end
