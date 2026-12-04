# No engine dependency. One real start, graphical terminal event, callback and raw return.
module AlolaHauNativeWitness
  class Contract
    attr_reader :phase, :commands, :decision

    def initialize
      @phase = :fresh
      @commands = 0
    end

    def require!(ok, why)
      raise "Hau AP06d witness: #{why}" unless ok
    end

    def started(battle, owner_ok)
      require!(@phase == :fresh && battle && owner_ok == true, "missing or duplicate owned battle start")
      @same = battle
      @phase = :started
    end

    def command(battle)
      require!(@phase == :started && @same.equal?(battle) && @commands < 24, "non-native or excessive commands")
      @commands += 1
    end

    def graphical_end(battle, decision, engine_decision)
      require!(@phase == :started && @same.equal?(battle) && @commands > 0 &&
               decision.is_a?(Integer) && [1,2].include?(decision) && decision == engine_decision,
               "scene did not end on a real win or loss")
      @phase = :graphic_end
      @decision = decision
    end

    def callback(decision, can_lose)
      require!(@phase == :graphic_end && decision.is_a?(Integer) && decision == @decision && can_lose.equal?(true),
               "wrong, duplicated or blackout-enabled after-battle callback")
      @phase = :callback
    end

    def returned(raw)
      require!(@phase == :callback && raw.is_a?(Integer) && raw == @decision,
               "skip, Boolean, or mismatched raw outcome")
      @phase = :proved
      @decision
    end
  end
end
