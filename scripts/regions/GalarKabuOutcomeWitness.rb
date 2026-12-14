# Native outcome observation only. The exact Kabu trial host publishes a
# verified 2-v-1 battle, rival roster and field contact; never create them here.
module BlueGalarKabuOutcomeWitness
  def self.bind_live!(battle,wild,player,partner,attest)
    return nil unless defined?(Battle)&&battle.is_a?(Battle)&&defined?(Pokemon)&&wild.is_a?(Pokemon)&&
      player.equal?($player)&&player&&defined?(NPCTrainer)&&partner.is_a?(NPCTrainer)&&
      partner.id.is_a?(Integer)&&partner.id!=player.id&&attest.is_a?(Proc)&&
      battle.pbSideSize(0)==2&&battle.pbSideSize(1)==1&&Array(battle.player).size==2&&
      Array(battle.player)[0].equal?(player)&&Array(battle.player)[1].equal?(partner)&&
      attest.call(:begin,battle,wild,player,partner)==true&&
      !battle.instance_variable_defined?(:@blue_galar_kabu_observation)
    return nil unless Battle::Battler.instance_methods.include?(:pbProcessMoveHit)&&battle.respond_to?(:pbThrowPokeBall,true)
    record=Observation.new(battle,wild,player,partner,attest)
    battle.instance_variable_set(:@blue_galar_kabu_observation,record)
    battle.singleton_class.prepend(CaptureWitness)
    unless Battle::Battler.ancestors.include?(DirectMoveWitness)
      Battle::Battler.prepend(DirectMoveWitness)
    end
    record
  end
  class Observation
    def initialize(battle,wild,player,partner,attest)
      @battle,@wild,@player,@partner,@attest=battle,wild,player,partner,attest
    end
    def target?(battler)
      !@ended&&battler&&battler.pokemon.equal?(@wild)
    end
    def native_move(user,battler,before)
      return unless !@outcome&&target?(battler)&&before.is_a?(Integer)&&before>0&&battler.hp<=0&&
        !battler.damageState.unaffected&&!battler.damageState.substitute&&
        battler.damageState.hpLost>=before&&
        @attest.call(:move,@battle,@wild,@player,@partner)==true
      @outcome=if @battle.pbOwnedByPlayer?(user.index)
        :player_knockout
      elsif @battle.pbGetOwnerFromBattlerIndex(user.index).equal?(@partner)
        :competing_trainer_knockout
      end
    end
    def record_capture!(caught)
      return unless !@ended&&!@outcome&&caught.is_a?(Array)&&caught.any?{|p|p.equal?(@wild)}&&
        @attest.call(:capture,@battle,@wild,@player,@partner)==true
      @outcome=:player_caught
    end
    def finish!(code)
      return nil if @ended
      @ended=true
      return nil unless code==@battle.decision&&@attest.call(:finish,@battle,@wild,@player,@partner)==true
      if code==4&&@outcome==:player_caught
        @outcome
      elsif code==1&&[:player_knockout,:competing_trainer_knockout].include?(@outcome)
        @outcome
      elsif code==3
        :fled
      elsif code==2
        :blackout
      end
    end
  end
  module DirectMoveWitness
    def pbProcessMoveHit(move,user,targets,hit_num,skip_accuracy)
      proof=@battle.instance_variable_get(:@blue_galar_kabu_observation)
      t=proof&&targets.find{|b|proof.target?(b)}
      hp=t&.hp
      result=super
      proof.native_move(user,t,hp) if result&&t
      result
    end
  end
  module CaptureWitness
    def pbThrowPokeBall(*args,&block)
      proof=instance_variable_get(:@blue_galar_kabu_observation)
      mark=Array(@caughtPokemon).dup
      result=super
      proof.record_capture!(@caughtPokemon) if proof&&Array(@caughtPokemon).length>mark.length
      result
    end
  end
  private_constant :Observation
end
