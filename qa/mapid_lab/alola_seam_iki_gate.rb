# AP06g offline contract. Load only in scratch; does not modify any RPG class or engine state.
module AlolaIkiSeamGate
  class Refused < StandardError; end

  class Proof
    # from (stood one tile before touch), touch, outside cap, landing, facing
    OUTBOUND=[[6010,7,2].freeze,[6010,7,1].freeze,[6010,7,0].freeze,[6000,14,24].freeze,8].freeze
    RETURN=[[6000,14,24].freeze,[6000,14,25].freeze,[6000,14,26].freeze,[6010,7,2].freeze,2].freeze
    attr_reader :stage, :decision

    def initialize
      @stage=:sealed
    end

    def need(ok,message)
      raise Refused,message unless ok
    end
    private :need

    # Call AFTER AssistedScene and the two scaler layers verified the genuine battle.
    # The living AP06e context cannot be passed in as untrusted request data.
    def bind!(witness,battle)
      ctx=Thread.current[AlolaFirstHauRoster::STATE_KEY]
      need(@stage==:sealed && ctx && ctx.battle.equal?(battle) &&
           ctx.layers.sort==[:campaign,:story] && ctx.attempt.starter==:ROWLET &&
           ctx.attempt.used.equal?(true) && ctx.attempt.accepted.equal?(true) &&
           ctx.attempt.receipt.nil? && ctx.attempt.owner_event.equal?(ctx.event) &&
           witness.instance_of?(AlolaHauNativeWitness::Contract) && witness.phase==:started &&
           witness.instance_variable_get(:@same).equal?(battle) &&
           AlolaFirstHauRoster.actor_owned?(ctx.map,ctx.player,ctx.interpreter,ctx.event),
           "no native owned first-Hau battle to bind")
      @ctx,@witness=ctx,witness
      @stage=:battle_owned
    end

    # Call AFTER AP06f proved the graphical decision, native callback, raw return.
    # Persist no receipt. A claimed raw decision or replay cannot create a permit.
    def authorize!(witness,attempt)
      c=@ctx
      need(@stage==:battle_owned && @witness.equal?(witness) && @ctx.attempt.equal?(attempt) &&
           !Thread.current[AlolaFirstHauRoster::STATE_KEY] && witness.phase==:proved &&
           witness.commands>0 && [1,2].include?(witness.decision) &&
           attempt.match==AlolaFirstHauRoster::MATCH && attempt.edition==:ULTRA_SUN &&
           attempt.starter==:ROWLET && attempt.status==:first_rival_pending &&
           attempt.receipt.nil? && attempt.used.equal?(true) && attempt.accepted.equal?(true) &&
           AlolaFirstHauRoster.actor_owned?(c.map,c.player,c.interpreter,c.event),
           "missing or stale ordered first-Hau result for this actor")
      @decision=witness.decision
      @stage=:can_leave
    end

    # Recheck the physical position immediately before taking the in-memory step.
    # A malformed or untimely request must not produce engine transfer parameters.
    def departure!(from,direction)
      leg=(@stage==:can_leave ? OUTBOUND : (@stage==:can_return ? RETURN : nil))
      need(leg && from==leg[0] && direction==leg[4],"seam closed or not at the owned approach")
      @stage=(@stage==:can_leave ? :leaving : :returning)
      leg
    end

    # Independently read the native touch event and observed landing. One leg
    # cannot be requested again to conceal another route transfer or a bounce.
    def arrival!(touch,landed,facing)
      leg=(@stage==:leaving ? OUTBOUND : (@stage==:returning ? RETURN : nil))
      if !(leg && touch==leg[1] && landed==leg[3] && facing==leg[4])
        invalidate! if leg
        raise Refused,"incorrect witnessed touch/landing/facing"
      end
      @stage=(@stage==:leaving ? :can_return : :complete)
    end

    def invalidate!
      @ctx=@witness=nil
      @stage=:closed
    end
  end
end
