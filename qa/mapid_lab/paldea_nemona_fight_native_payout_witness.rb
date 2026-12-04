# Detached A04n QA observer, not loaded by a game or a map.
# Never replace an engine reward or change moneyGain, NO_MONEY_LOSS or anything in other battles.
require_relative "paldea_nemona_fight_native_owner_guard"

module PaldeaA04nPayoutWitness
  Guard=PaldeaA04nNemonaExactOwner
  KEY=:paldea_a04n_reward_witness
  class Proof
    attr_reader :observed
    def initialize(player,stats,attempt)
      @player,@stats,@attempt=player,stats,attempt
      @start=snapshot
      PaldeaA04nPayoutWitness.need(@start.all? { |x| x.is_a?(Integer) && x>=0 },"bad wallet state")
      @observed=[]
    end

    def snapshot
      [@player.money,@stats.battle_money_gained,@stats.battle_money_lost]
    end

    def party_fingerprint
      @player.party.map do |p|
        [p.object_id,p.species,p.level,p.exp,p.hp,p.item_id,p.moves.map { |m| [m.id,m.pp] }]
      end
    end

    def matches?(battle)
      c=Thread.current[Guard::KEY]
      c && c.attempt.equal?(@attempt) && c.battle.equal?(battle) &&
        c.layers.sort==Guard::LAYERS.sort &&
        Guard.owner?(c.map,c.hero,c.interpreter,c.attempt.event) &&
        Array(battle.opponent).length==1 && Array(battle.opponent).first.equal?(c.trainer)
    end

    def observe(battle,kind)
      return yield unless matches?(battle)
      need=PaldeaA04nPayoutWitness.method(:need)
      target_kind={1=>:gain,2=>:loss}.fetch(battle.decision,nil)
      trainer=Array(battle.opponent).first
      field=battle.instance_variable_get(:@field).effects
      need.call(@observed.empty? && kind==target_kind && snapshot==@start && battle.moneyGain &&
                battle.internalBattle && battle.canLose && battle.send(:pbPlayer).equal?(@player) &&
                BlueCampaign.active? && BlueStory.stage==0 && @player.badge_count==0 &&
                trainer.base_money==30 && BlueJourney.gym_name(trainer.name).nil? &&
                trainer.party.map(&:level)==[8,9] && @player.party.length==1 &&
                @player.party[0].species==@attempt.starter &&
                !field[PBEffects::AmuletCoin] && !field[PBEffects::HappyHour] &&
                field[PBEffects::PayDay]==0,
                "reward was not one exact no-bonus Journey end or wallet already changed")
      before_party=party_fingerprint
      need.call(@start[0]<Settings::MAX_MONEY-270 && @start[0]>40,"wallet clamp obscures the evidence")
      need.call(battle.send(:pbMaxLevelInTeam,1,0)==9,"wrong maximum opponent level")
      if kind==:gain
        delta=270
      else
        need.call(@player.party.first.level==5 && battle.send(:pbMaxLevelInTeam,0,0)==5,
                  "wrong maximum level for the Lv.5 loss fixture")
        delta=$game_switches[Settings::NO_MONEY_LOSS] ? 0 : -40
      end
      result=yield  # exclusively native payout / debit, no scripted add/remove here
      wanted=[@start[0]+delta,@start[1]+[delta,0].max,@start[2]+[-delta,0].max]
      need.call(snapshot==wanted && before_party==party_fingerprint,
                "native payout differs from level × trainer rate, debit rule, or changed the party")
      @observed << [battle.decision,kind,delta]
      result
    end

    def finish(raw)
      PaldeaA04nPayoutWitness.need(@observed.map(&:first)==[raw],"missing raw native money event")
      @observed.fetch(0)
    end

    def restore
      # Same disposable in-memory player/stats after witness, never a user save/load.
      @player.money,@stats.battle_money_gained,@stats.battle_money_lost=@start
      PaldeaA04nPayoutWitness.need(snapshot==@start,"scratch wallet restoration failed")
    end
  end

  def self.need(ok,message)
    raise "A04n payout QA: #{message}" unless ok
  end

  def self.measure(player:,stats:,attempt:)
    c=Thread.current[Guard::KEY]
    need(!Thread.current[KEY] && c && c.attempt.equal?(attempt) && player.equal?($player) &&
         stats.equal?($stats),"no exact owned disposable battle attempt")
    proof=Proof.new(player,stats,attempt)
    Thread.current[KEY]=proof
    begin
      raw=yield
      proof.finish(raw)
    ensure
      Thread.current[KEY]=nil
      proof.restore
    end
  end

  module Observer
    def pbGainMoney
      p=Thread.current[KEY]
      return super unless p
      p.observe(self,:gain) { super }
    end
    def pbLoseMoney
      p=Thread.current[KEY]
      return super unless p
      p.observe(self,:loss) { super }
    end
  end
end
