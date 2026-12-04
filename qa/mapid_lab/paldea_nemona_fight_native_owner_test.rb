# Light, real copied-source contract tests; never load Game.exe or a save.
require_relative "paldea_nemona_fight_native_scaler_source_test"
require_relative "paldea_nemona_fight_native_copied_adapters"

class PaldeaA04nOwnerContractTest < Minitest::Test
  Guard=PaldeaA04nNemonaExactOwner
  Copies=PaldeaA04nCopiedAdapters
  Event=Struct.new(:id,:trigger,:character_name,:x,:y,:direction,:list)
  Command=Struct.new(:code,:parameters)
  Route=Struct.new(:repeat,:skippable,:list)
  Map=Struct.new(:map_id,:events)
  Hero=Struct.new(:x,:y,:direction)
  Interpreter=Struct.new(:get_self,:running?)
  Move=Struct.new(:id)
  Trainer=Struct.new(:name,:trainer_type,:version,:items,:party)
  class Member < Struct.new(:species,:level,:gender,:ability_id,:item_id,:attacks,
                            :terastal_able?,:tera_type,:hp)
    def moves; attacks.map { |id| Move.new(id) }; end
    def moves=(v); self.attacks=v; end
    def calc_stats; end
    def heal; end
  end

  def build(starter)
    @hero=Hero.new(28,2,2)
    @actor=Event.new(1,0,"NPC_SV_Nemona",28,3,8,[])
    commands=[209,210,209,210,355,123,0].map { |code| Command.new(code,[]) }
    commands[0].parameters=[1,Route.new(false,false,[4,4,19,0].map { |code| Command.new(code,[]) })]
    commands[2].parameters=[-1,Route.new(false,false,[16,0].map { |code| Command.new(code,[]) })]
    commands[4].parameters=[Guard::CALLBACK]
    commands[5].parameters=["A",0]
    @event=Event.new(2,1,"",28,2,8,commands)
    @map=Map.new(8012,{1=>@actor,2=>@event})
    @interp=Interpreter.new(@event,true)
    @attempt=Guard::Attempt.new(marker: :a04n_detached_only,starter:starter,event:@event,used:false)
    team=[Guard::ROSTERS.fetch(starter),Guard::PAWMI].map do |shape|
      Member.new(*shape,20)
    end
    @trainer=Trainer.new("Nemona",Guard::TYPE,0,[:TERAORB],team)
  end

  def attempt(&block)
    Guard.with_attempt(map:@map,hero:@hero,interpreter:@interp,attempt:@attempt,trainer:@trainer,&block)
  end

  def installed_copy(order)
    klass=Class.new(PaldeaA04nBattle)
    order.each { |layer| klass.prepend(Copies.copy(layer)) }
    klass
  end

  def fight(klass,trainer=@trainer)
    klass.new(nil,[],trainer.party.dup,[],[trainer])
  end

  def same_roster(fight)
    assert_same(@trainer,fight.opponents.first)
    @trainer.party.zip(fight.pokemon).each { |p,actual| assert_same(p,actual) }
    assert_equal([8,9],fight.pokemon.map(&:level))
    assert_equal(350,fight.instance_variable_get(:@blue_story_cap),"unrelated Story mechanics changed")
    assert_equal([:observed,:campaign],fight.instance_variable_get(:@blue_mechanics))
  end

  def ordinary_scaling(fight)
    assert_equal([24,24],fight.pokemon.map(&:level))
    assert_equal([:STOCK_SCALER],fight.pokemon.first.attacks)
    refute_same(@trainer,fight.opponents.first)
  end

  def test_immutable_exact_party_for_three_starters_and_both_adapter_orders_only_once
    [%i[campaign story],%i[story campaign]].each do |order|
      klass=installed_copy(order)
      Guard::ROSTERS.keys.each do |starter|
        build(starter)
        original=@trainer.party.map(&:to_a)
        attempt do
          same_roster(fight(klass))
          ordinary_scaling(fight(klass)) # second battle in same attempt
        end
        assert_equal(original,@trainer.party.map(&:to_a))
        assert(@attempt.used)
        attempt { ordinary_scaling(fight(klass)) } # repeated callback
      end
    end
  end

  def test_refuses_near_matches_and_keeps_other_trainers_and_modes_ordinary
    klass=installed_copy(%i[story campaign])
    cases={
      map: -> { @map.map_id=8002 },
      hero: -> { @hero.x=27 },
      actor: -> { @actor.character_name="NPC_Else" },
      interpreter: -> { @interp["running?"]=false },
      copied_event: -> { @attempt.event=@event.dup },
      script: -> { @event.list[4].parameters=["unexpected"] },
      movement: -> { @event.list[0].parameters[1].list[0].code=3 },
      pages: -> { @event.list[5].parameters=["B",0] },
      name: -> { @trainer.name="Otro" },
      version: -> { @trainer.version=1 },
      starter: -> { @attempt.starter=:QUAXLY },
      move: -> { @trainer.party.first.attacks=[:GROWL] },
      tera: -> { @trainer.party.last.tera_type=:WATER },
      enabled_lead_tera: -> { @trainer.party.first["terastal_able?"]=true }
    }
    cases.each do |name,change|
      build(:FUECOCO)
      instance_exec(&change)
      attempt { ordinary_scaling(fight(klass)) }
      refute(@attempt.used,name)
    end
    build(:FUECOCO)
    ordinary_scaling(fight(klass)) # same name, same map, no actual owner callback
    attempt do
      other=@trainer.dup
      other.party=@trainer.party.map(&:dup)
      ordinary_scaling(fight(klass,other))
      attempt { ordinary_scaling(fight(klass)) } # nested, suppressed
      same_roster(fight(klass))
    end
  end

  def test_disabled_lead_can_have_a_latent_type_without_changing_the_authored_roster
    build(:FUECOCO)
    @trainer.party.first.tera_type=:GRASS
    attempt { same_roster(fight(installed_copy(%i[story campaign]))) }
  end

  def test_scope_unwinds_even_if_test_raises
    build(:SPRIGATITO)
    klass=installed_copy(%i[campaign story])
    assert_raises(RuntimeError) { attempt { raise "scratch-only abort" } }
    assert_nil(Thread.current[Guard::KEY])
    assert(@attempt.used)
    ordinary_scaling(fight(klass))
  end
end
