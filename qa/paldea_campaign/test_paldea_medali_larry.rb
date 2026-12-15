require_relative "test_paldea_kofu_quest"
require_relative "paldea_gym_battle_kit"
require_relative "paldea_medali_larry"

class TestPaldeaMedali < Minitest::Test
  Q=PaldeaMedali
  Map=Struct.new(:map_id,:events)
  Actor=Struct.new(:name,:x,:y)
  Player=Struct.new(:money)
  Bag=Struct.new(:pockets,:space) do
    def quantity(key); pockets[0].fetch(key,0); end
    def can_add?(*); space; end
    def add_all(key,amount); pockets[0][key]=quantity(key)+amount; true; end
  end

  def setup
    @world=Object.new
    @world.instance_variable_set(:@briefed,true)
    @player=Player.new(100)
    @bag=Bag.new([{}],false)
    @fights=0
    @heals=0
  end

  def actor(key,map_id=8009,forgery=false)
    event=Actor.new("Paldea: #{Q::LABEL.fetch(key)} [QA]",1,2)
    [Map.new(map_id,{8=>event}),forgery ? event.dup : event,8,key]
  end

  def order(answers=Q::ANSWER, map_id=8009)
    Q.apply(@world,*actor(:menu,map_id),answers)
  end

  def fight(role,result=1)
    map,event,id,_=actor(role)
    Q.battle(world:@world,map:map,event:event,id:id,role:role,player:@player,
       fight:->(*_args) { @fights+=1; result },heal:-> { @heals+=1 },
       bag:@bag,machine:-> { true })
  end

  def test_recipe_does_not_force_optional_battles_and_is_idempotent
    assert_equal :registration_required,order
    assert_equal :wrong_owner,Q.apply(@world,*actor(:register,8009,true))
    assert_equal :registered,Q.apply(@world,*actor(:register))
    assert_equal :wrong_owner,order(Q::ANSWER,8006)
    assert_equal :bad_order,order([:rice,:small,:crispy,:lemon])
    assert_equal :wrong_order,fight(:larry)
    assert_equal :passed,order
    assert_equal :already_passed,order
    assert_equal 0,@fights
    assert_equal :lost_retry,fight(:larry,2)
    assert_equal 1,@heals
    assert_equal 100,@player.money
    refute Q.badge?(@world)
    assert_equal :reward_pending,fight(:larry)
    assert_equal 6580,@player.money
    @world=Marshal.load(Marshal.dump(@world))
    @bag.space=true
    assert Q.badge?(@world)
    assert_equal :granted,fight(:larry)
    assert_equal :already_claimed,fight(:larry)
    assert_equal 1,@bag.quantity(Q::TM)
    assert_equal 2,@fights
  end

  def test_optionals_share_hint_after_native_win_only
    assert_equal :registered,Q.apply(@world,*actor(:register))
    assert_equal :lost_retry,fight(:adara,2)
    assert_equal :unfinished,fight(:adara,0)
    assert_equal :hint,fight(:adara)
    assert_equal :hint,fight(:adara)
    assert_equal 3,@fights
    assert_equal 4860,@player.money
    refute Q.passed?(@world)
  end

  def test_signed_roster
    assert_equal [[:KOMALA,35],[:DUDUNSPARCE,35],[:STARAPTOR,36]],Q::TEAM.map { |p| p.take(2) }
    assert_equal [nil,nil,:NORMAL],Q::TEAM.map(&:last)
    assert_equal [:GUMSHOOS,:GREEDENT],Q::STUDENTS[:adara][2].map(&:first)
    assert_equal [:rice,:medium,:crispy,:lemon],Q::ANSWER
  end
end

require_relative "paldea_cascarrafa_kofu"

class TestPaldeaOwnedProfiles < Minitest::Test
  class SimulatedPokemon
    def initialize(species,types); @species=species; @native=types; end
    attr_reader :species
    def types; @native.dup; end
    prepend PaldeaCascarrafaKofu::RegionalWugtrio
    prepend PaldeaGymBattleKit::OwnedTypes
  end

  def test_larry_type_is_exact_object_scoped_and_rolled_back_on_failure
    kit=PaldeaGymBattleKit
    enemy=SimulatedPokemon.new(:DUDUNSPARCE,[:NORMAL,:GROUND])
    incidental=enemy.dup
    frozen_before=Marshal.dump(enemy)
    assert_raises(IOError) do
      kit.with_owned_types([[enemy,[:NORMAL]]]) do
        assert_equal [:NORMAL],enemy.types
        assert_equal [:NORMAL,:GROUND],incidental.types
        assert_equal frozen_before,Marshal.dump(enemy)
        raise IOError
      end
    end
    assert_equal [:NORMAL,:GROUND],enemy.types
    assert_equal [:NORMAL,:GROUND],incidental.types
    assert_nil kit.active_ace
  end

  def test_kofu_water_type_never_tags_player_storage
    gym=PaldeaCascarrafaKofu
    enemy=SimulatedPokemon.new(:WUGTRIO,[:ROCK,:WATER])
    own=enemy.dup
    before=Marshal.dump(enemy)
    assert_raises(IOError) do
      gym.with_water_foe(enemy) do
        assert_equal [:WATER],enemy.types
        assert_equal [:ROCK,:WATER],own.types
        assert_equal before,Marshal.dump(enemy)
        raise IOError
      end
    end
    assert_equal [:ROCK,:WATER],enemy.types
    assert_equal [:ROCK,:WATER],own.types
  end
end
