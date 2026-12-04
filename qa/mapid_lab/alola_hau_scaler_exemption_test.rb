require "minitest/autorun"
require_relative "alola_hau_scaler_exemption"
require_relative "alola_hau_scaler_source_probe"

# Minimal engine-shaped inputs: real Teams initializers are evaluated from
# source, surrounding reducers are fixtures; this is not a Game.exe proof.
module BlueCampaign
  def self.active?; true; end
  def self.boss?(_); false; end
  def self.trainer_level(_); 35; end
  def self.expand_master_teams(trainers,_); trainers; end
end
module BlueEvolutionScaling
  def self.upgrade_trainer!(p)
    p.species=:BRIONNE if p.species==:POPPLIO && p.level>20
  end
  def self.legitimate_trainer_form?(p); p.species==:BRIONNE; end
end
module BlueBattleOptions
  def self.snapshot(m); m; end
end
module BlueStory
  def self.regional_first_boss?(_); false; end
  def self.enabled?; true; end
  def self.cap; 350; end
  def self.context; nil; end
  def self.adjust(p,_); p.clone; end
end
module BlueTrainerMoves
  def self.apply(b)
    b.foes.first.party.first.moves=[StructMove.new(:SING)]
  end
end

StructMove=Struct.new(:id)
Mon=Struct.new(:species,:level,:gender,:ability_id,:item_id,:moves,:hp) do
  def calc_stats; end
  def heal; self.hp=1; end
end
Trainer=Struct.new(:trainer_type,:name,:version,:party)
Map=Struct.new(:map_id,:events)
Player=Struct.new(:x,:y)
TestInterpreter=Struct.new(:active,:get_self) do
  def running?; active; end
end
Cmd=Struct.new(:code,:parameters)
Actor=Struct.new(:id,:x,:y,:character_name,:trigger,:list)

class AlolaBattleBoundary
  attr_reader :foes,:foe_party
  def initialize(*args)
    @foes=args[4]
    @foe_party=args[2]
  end
  def trainerBattle?; true; end
end

class TestHauExemption < Minitest::Test
  G=AlolaFirstHauRoster
  P=AlolaHauScalerSourceProbe
  def setup
    @actor=Actor.new(2,8,5,"NPC_USUM_Hau",0,[Cmd.new(355,[G::CALLBACK]),Cmd.new(0,[])])
    @map=Map.new(6010,{2=>@actor})
    @player=Player.new(7,5)
    @interpreter=TestInterpreter.new(true,@actor)
  end

  def attempt(starter=:ROWLET, **over)
    G::Attempt.new(**{match:G::MATCH,edition: :ULTRA_SUN,starter:starter,
      status: :first_rival_pending,receipt:nil,accepted:true,owner_event:@actor,used:false}.merge(over))
  end

  def trainer(starter=:ROWLET)
    version,(species,lvl,gender,ability,item,moves)=G::EXPECTED.fetch(starter)
    Trainer.new(G::TYPE,"Hau",version,[Mon.new(species,lvl,gender,ability,item,moves.map { |m| StructMove.new(m) },1)])
  end

  def adapters(patched,order=[:campaign,:story])
    cls=Class.new(AlolaBattleBoundary)
    order.each { |layer| cls.prepend(P.teams(layer,patched)) }
    cls
  end

  def battle(klass,t, party=nil)
    klass.new(nil,nil,party || t.party.dup,nil,[t])
  end

  def shape(b)
    b.foes.map { |t| [t.trainer_type,t.name,t.version,t.party.map do |p|
      [p.species,p.level,p.gender,p.ability_id,p.item_id,p.moves.map(&:id)]
    end] }
  end

  def scoped(ticket,t,&block)
    G.with_attempt(map:@map,player:@player,interpreter:@interpreter,event:@actor,
                   attempt:ticket,trainer:t,&block)
  end

  def test_real_copy_preserves_exact_fixed_team_in_either_adapter_order
    [[:campaign,:story],[:story,:campaign]].each do |order|
      G::EXPECTED.each_key do |starter|
        t=trainer(starter)
        receipt=attempt(starter)
        p=scoped(receipt,t) { battle(adapters(true,order),t) }
        assert_same t,p.foes.first
        assert_same t.party.first,p.foe_party.first
        assert_equal [G::EXPECTED[starter][1]],shape(p).first.last
        assert_equal :campaign,p.instance_variable_get(:@blue_mechanics)
      end
    end
  end

  def test_old_normal_roster_behavior_remains_identical
    [[:campaign,:story],[:story,:campaign]].each do |order|
      oracle=adapters(false,order)
      trial=adapters(true,order)
      t=trainer
      default_shape=shape(battle(oracle,t))
      assert_equal [[:BRIONNE,35,1,:TORRENT,nil,[:SING]]],default_shape.first.last
      assert_equal default_shape,shape(battle(trial,t))
      same_type_later=trainer
      same_type_later.name="Hau (Festival)"
      same_type_later.version=9
      scoped(attempt,t) do
        assert_equal shape(battle(oracle,same_type_later)),shape(battle(trial,same_type_later))
        assert_equal [G::EXPECTED[:ROWLET][1]],shape(battle(trial,t)).first.last
      end
    end
  end

  def test_decline_later_completed_match_and_unknown_version_use_stock
    [attempt(accepted:false),attempt(receipt:"finished"),
     attempt(status: :post_festival),attempt(edition: :SUN),attempt(used:true)].each do |a|
      t=trainer
      result=scoped(a,t) { battle(adapters(true),t) }
      assert_equal shape(battle(adapters(false),t)),shape(result)
    end
    t=trainer
    t.version=5
    assert_equal shape(battle(adapters(false),t)),shape(scoped(attempt,t) { battle(adapters(true),t) })
  end

  def test_map_interpreter_actor_and_party_ownership_fail_closed
    t=trainer
    test_class=adapters(true)
    @map.map_id=6000
    assert_equal 35,scoped(attempt,t) { battle(test_class,t) }.foe_party.first.level
    @map.map_id=6010
    @interpreter.get_self=@actor.dup
    assert_equal 35,scoped(attempt,t) { battle(test_class,t) }.foe_party.first.level
    @interpreter.get_self=@actor
    @map.events[2]=@actor.dup
    assert_equal 35,scoped(attempt,t) { battle(test_class,t) }.foe_party.first.level
    @map.events[2]=@actor
    assert_equal 35,scoped(attempt,t) { battle(test_class,t,[t.party.first.dup]) }.foe_party.first.level
    @actor.character_name="NPC_PLACEHOLDER"
    assert_equal 35,scoped(attempt,t) { battle(test_class,t) }.foe_party.first.level
  end

  def test_scope_is_one_battle_and_ensures_cleanup
    t=trainer
    a=attempt
    test_class=adapters(true)
    scoped(a,t) do
      # A nested call is not entitled to borrow the active owner's scope.
      scoped(attempt,t) do
        assert_equal 35,battle(test_class,t).foe_party.first.level
      end
      assert_equal 5,battle(test_class,t).foe_party.first.level
      assert_equal 35,battle(test_class,t).foe_party.first.level
    end
    assert_equal 35,scoped(a,t) { battle(test_class,t) }.foe_party.first.level
    assert_raises(RuntimeError) { scoped(attempt,t) { raise "aborted scratch battle" } }
    assert_equal 35,battle(test_class,t).foe_party.first.level
  end
end
