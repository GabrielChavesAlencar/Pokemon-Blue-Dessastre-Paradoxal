# Light tested semantics with pinned official v21.1 money methods, not a game.
require "digest"
require_relative "paldea_nemona_fight_native_owner_test"
require_relative "paldea_nemona_fight_native_payout_witness"

class Integer
  # Standalone QA process only. The native v21.1 engine provides this formatting.
  def to_s_formatted; to_s; end
end
module PBEffects
  AmuletCoin=0
  HappyHour=1
  PayDay=2
end
module Settings
  NO_MONEY_LOSS=18
  MAX_MONEY=999_999
end
module BlueJourney
  def self.gym_name(name); name=="Brock" ? name : nil; end
end
module BlueStory
  def self.stage; 0; end
end

module PaldeaPinnedV21MoneyMethods
  BLOB="54d4f8d6a10df57937838b36ec145a96fdc7b91e".freeze
  def self.load(path)
    bytes=File.binread(path)
    actual=Digest::SHA1.hexdigest("blob #{bytes.bytesize}\0"+bytes)
    raise "wrong exact official v21.1 Battle_StartAndEnd source" unless actual==BLOB
    source=bytes.gsub("\r\n","\n")
    start="  def pbGainMoney\n"
    split="  def pbLoseMoney\n"
    end_marker="  def pbEndOfBattle\n"
    raise "wrong exact payout method delimiters" unless [start,split,end_marker].all? { |x| source.scan(x).length==1 }
    range=source.index(start)...source.index(end_marker)
    module_eval(source[range],"v21.1:Battle_StartAndEnd",1)
  end
end

class PaldeaA04nPayoutSourceTest < Minitest::Test
  W=PaldeaA04nPayoutWitness
  C=PaldeaA04nSourceContract
  H=PaldeaA04nOwnerContractTest
  Player=Struct.new(:party,:money,:badge_count)
  Stats=Struct.new(:battle_money_gained,:battle_money_lost)
  Field=Struct.new(:effects)
  Action=Struct.new(:id,:pp)
  class Starter < Struct.new(:species,:level,:exp,:hp,:item_id,:moves); end

  class StockMoneyTrainer < H::Trainer
    def base_money; 30; end # verified v21.1 default and exact stock Nemona trainer record
    prepend C.exact_body("Campaign.rb","TrainerMoney","\n  module Setup\n")
  end
  class StockPayoutBattle < PaldeaA04nBattle
    attr_accessor :decision,:canLose,:expGain
    attr_reader :opponent # Essentials Battle exposes this singular accessor
    include PaldeaPinnedV21MoneyMethods
    def initialize(_scene,hero,pokemon,_owner,trainers)
      super
      @player_pokemon=hero
      @opponent=trainers
      @canLose=true
      @field=Field.new([false,false,0])
    end
    def pbPlayer; $player; end
    def pbMaxLevelInTeam(side,owner)
      return @player_pokemon.map(&:level).max if side==0
      @opponent.fetch(owner).party.map(&:level).max
    end
    def _INTL(x,*); x; end
    def pbDisplayPaused(msg); (@notices||=[]) << msg; end
    prepend W::Observer
  end
  # Native preparation's stock no-money starting point followed by the exact Journey adapter.
  class Prep
    def prepare_battle(battle)
      battle.moneyGain=false
      battle.internalBattle=false
      battle.expGain=false
    end
  end
  class JourneyPrep < Prep
    prepend C.exact_body("Campaign.rb","Preparation","\n  module TrainerMoney\n")
    prepend C.exact_body("Journey.rb","Preparation","\n  module Wild\n")
  end

  def setup
    @old=[$player,$stats,$game_switches]
    $game_switches=Hash.new(false)
    $stats=Stats.new(24,16)
    @wallet_before=[1500,24,16]
    PaldeaPinnedV21MoneyMethods.load(ENV.fetch("BLUE_A04N_OFFICIAL_MONEY_SOURCE"))
  end

  def teardown
    $player,$stats,$game_switches=@old
  end
  def owner(starter)
    h=H.new("wallet")
    h.build(starter)
    keys=[:map,:hero,:interp,:event,:attempt,:trainer]
    map,hero,interp,event,attempt,proto=keys.map { |k| h.instance_variable_get("@#{k}") }
    t=StockMoneyTrainer.new(*proto.to_a)
    [map,hero,interp,attempt,t]
  end
  def wallet
    [$player.money,$stats.battle_money_gained,$stats.battle_money_lost]
  end
  def invoke(starter,n,raw,protected_loss=false,malformed=false)
    with_amount=nil
    map,hero,interp,attempt,trainer=owner(starter)
    $player=Player.new([Starter.new(starter,n,40,1,nil,[Action.new(:GROWL,1)])],1500,0)
    $game_switches[Settings::NO_MONEY_LOSS]=protected_loss
    klass=Class.new(StockPayoutBattle)
    [:story,:campaign].each { |l| klass.prepend(PaldeaA04nCopiedAdapters.copy(l)) }
    args=[nil,$player.party,trainer.party.dup,[],[trainer]]
    observed=W::Guard.with_attempt(map:map,hero:hero,interpreter:interp,attempt:attempt,trainer:trainer) do
      W.measure(player:$player,stats:$stats,attempt:attempt) do
        b=klass.new(*args)
        JourneyPrep.new.prepare_battle(b)
        assert_equal([true,true,true],[b.moneyGain,b.internalBattle,b.expGain])
        b.decision=raw
        b.instance_variable_get(:@field).effects[PBEffects::PayDay]=4 if malformed
        raw==1 ? b.pbGainMoney : b.pbLoseMoney
        with_amount=wallet
        raw
      end
    end
    assert_equal(@wallet_before,wallet,"test wallet slice not restored")
    [observed,with_amount]
  end

  def test_two_wins_overrides_core_no_money_and_records_270_only_in_scratch
    assert_equal([[1,:gain,270],[1770,294,16]],invoke(:FUECOCO,35,1))
    assert_equal([[1,:gain,270],[1770,294,16]],invoke(:SPRIGATITO,35,1))
  end

  def test_loss_debits_40_even_with_can_lose_if_native_switch_allows_it
    assert_equal([[2,:loss,-40],[1460,24,56]],invoke(:QUAXLY,5,2))
    assert_equal([[2,:loss,0],[1500,24,16]],invoke(:QUAXLY,5,2,true))
  end

  def test_rejects_bonuses_and_restores_wallet_on_failure_without_moving_party
    assert_raises(RuntimeError) { invoke(:FUECOCO,35,1,false,true) }
    assert_equal(@wallet_before,wallet)
    assert_nil(Thread.current[W::KEY])
    assert_nil(Thread.current[W::Guard::KEY])
  end

  def test_unowned_stock_payout_behaves_normally_and_is_not_rolled_back
    map,hero,interp,attempt,trainer=owner(:FUECOCO)
    $player=Player.new([Starter.new(:FUECOCO,5,0,1,nil,[])],1500,0)
    assert_raises(RuntimeError) { W.measure(player:$player,stats:$stats,attempt:attempt){ 1 } }
    b=StockPayoutBattle.new(nil,$player.party,trainer.party.dup,[],[trainer])
    JourneyPrep.new.prepare_battle(b)
    b.decision=1
    b.pbGainMoney
    assert_equal([1770,294,16],wallet)
  end
end
