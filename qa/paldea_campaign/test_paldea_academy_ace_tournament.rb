require "minitest/autorun"
require_relative "paldea_academy_ace_tournament"
require_relative "paldea_academy_ace_rosters"
require_relative "paldea_academy_ace_native_battle"
require_relative "paldea_mochi_mayhem"

module PaldeaBlueberryEliteLeague
  module A
    STORE=:@test_save
    def self.current_state(g); g.instance_variable_get(STORE) || {}.freeze; end
  end
  module C
    def self.live(id,actor); $ace_test_ctx.merge(id:id,event:actor); end
    module F
      def self.owner?(map,event,id,expected); map.events[id].equal?(event) && event.name==expected; end
    end
  end
end
module PaldeaExpansionGate
  def self.base_ending?(g); PaldeaBlueberryEliteLeague::A.current_state(g)[:base]==true; end
  def self.kitakami_ending?(g); PaldeaBlueberryEliteLeague::A.current_state(g)[:teal]==true; end
  def self.blueberry_ending?(g); PaldeaBlueberryEliteLeague::A.current_state(g)[:indigo]==true; end
end
module PaldeaKitakamiEnding
  def self.state(_); {step: :ended,personal_id:5}; end
end
module PaldeaIndigoUnderdepths
  def self.state(_); {step: :ended,caught:6}; end
end
module PaldeaAcademyAceOwnedScenes
  def self.present(scene,ctx); ctx.fetch(:show).call(scene); end
end
A=PaldeaAcademyAceTournament
SAVE=PaldeaBlueberryEliteLeague::A
MAP=Struct.new(:map_id,:events)
ACTOR=Struct.new(:name)
HERO=Struct.new(:x,:y)
PLAYER=Struct.new(:party,:money)
MON=Struct.new(:able?)
ROWS=A::GYMS.merge(A::ADMIN.keys.to_h { |k| [k,A::ACADEMY] }, A::FIRST.to_h { |k| [k,A::COURTYARD] })
BLUE_PALDEA_ACADEMY_ACE_BINDINGS=ROWS.each_with_index.to_h { |(k,map),i| [k,[map,i+1,[11,22],"Paldea: Academy Ace fixture #{k}"]] }.freeze
class AcademyAceTest < Minitest::Test
  def setup
    @g=Object.new
    @other={base:true,teal:true,indigo:true,untouched:{johto:11,galar:7}.freeze}.freeze
    @g.instance_variable_set(SAVE::STORE,@other)
    @valid=true
    @cutscene=true
    $player=PLAYER.new([MON.new(true),MON.new(true)],400)
  end
  def teardown
    $player=nil
    $ace_test_ctx=nil
  end
  def run_step(kind,result:1,wrong: nil,during: nil)
    mid,id,xy,name=BLUE_PALDEA_ACADEMY_ACE_BINDINGS.fetch(kind)
    e=ACTOR.new(name)
    $ace_test_ctx={global:@g,map:MAP.new(mid,{id=>e}),hero:HERO.new(*xy),still_here:-> {@valid},
      show:-> (part) {assert_equal kind,part; during&.call; @cutscene}}
    actor=e
    case wrong
    when :map then $ace_test_ctx[:map].map_id=9000
    when :pos then $ace_test_ctx[:hero].x+=1
    when :event then actor=ACTOR.new(name)
    when :id then id=1000
    end
    invoked=-> (actual,ctx) { assert_equal kind,actual; assert_same @g,ctx[:global]; during&.call; result }
    return A.use(id,actor,kind) if result==:native_unmounted
    PaldeaAcademyAceNativeBattle.stub(:run,invoked) { A.use(id,actor,kind) }
  end
  def unlock
    assert_equal :inspection,run_step(:briefing)
    A::GYMS.keys.reverse.each { |gym| assert_equal :won,run_step(gym) }
    assert_equal :ready,run_step(:report)
  end
  def finish
    assert_equal :running,run_step(:entry)
    A::FIRST.each { |opp| assert_equal :won,run_step(opp) }
    assert_equal :complete,run_step(:ceremony)
  end
  def test_no_base_ending_or_forged_context
    @g.instance_variable_set(SAVE::STORE,@other.merge(base:false).freeze)
    assert_equal :locked,run_step(:briefing)
    refute A.mochi_prerequisite?(@g)
    @g.instance_variable_set(SAVE::STORE,@other)
    %i[map pos id event].each { |what| assert_equal :wrong_owner,run_step(:briefing,wrong:what) }
    @cutscene=false
    assert_equal :cancelled,run_step(:briefing)
    @cutscene=true
    assert_equal :stale,run_step(:briefing,during:-> { @valid=false })
    assert_equal @other,SAVE.current_state(@g)
  end
  def test_inspections_in_any_order_only_from_true_wins
    assert_equal :locked,run_step(:entry)
    assert_equal :inspection,run_step(:briefing)
    assert_equal :locked,run_step(:report)
    assert_equal :unfinished,run_step(:katy,result: :native_unmounted)
    assert_equal :lost,run_step(:katy,result:2)
    refute A.gym_credit?(@g,:katy)
    assert_equal :won,run_step(:katy)
    assert A.gym_credit?(@g,:katy)
    assert_equal :already,run_step(:katy)
    assert_equal :locked,run_step(:report)
    $player.party.pop
    assert_equal :need_party,run_step(:ryme)
    $player.party<<MON.new(true)
    A::GYMS.keys.reverse.reject { |s| s==:katy }.each { |gym| assert_equal :won,run_step(gym) }
    assert_equal :ready,run_step(:report)
    refute A.participated?(@g)
    refute A.mochi_prerequisite?(@g)
  end
  def test_round_order_reset_and_retry_without_cash_or_repeating_gyms
    unlock
    assert_equal :running,run_step(:entry)
    assert_equal :locked,run_step(:jacq)
    assert_equal :unfinished,run_step(:arven,result:true)
    assert_equal :won,run_step(:arven)
    assert A.participated?(@g)
    assert_equal :lost,run_step(:jacq,result:5)
    assert_equal [:ready,0,A::FULL],A.state(@g).values_at(:phase,:round,:gyms)
    assert_equal :locked,run_step(:geeta)
    refute A.mochi_prerequisite?(@g)
    finish
    assert A.mochi_prerequisite?(@g)
    assert_equal 400,$player.money
    assert_equal @other,SAVE.current_state(@g).reject { |k| k==A::KEY }
    assert_equal :locked,run_step(:entry)
    assert_equal :locked,run_step(:ceremony)
  end
  def test_mochi_reads_real_receipt_not_a_fixture_flag
    refute PaldeaMochiMayhem.eligible?(@g)
    unlock
    assert_equal :running,run_step(:entry)
    assert_equal :lost,run_step(:arven,result:2)
    assert A.participated?(@g)
    refute PaldeaMochiMayhem.eligible?(@g)
    finish
    assert PaldeaMochiMayhem.eligible?(@g)
    refute PaldeaMochiMayhem.eligible?(Object.new)
    @g.instance_variable_set(SAVE::STORE,SAVE.current_state(@g).merge(teal:false))
    refute PaldeaMochiMayhem.eligible?(@g)
  end
end
