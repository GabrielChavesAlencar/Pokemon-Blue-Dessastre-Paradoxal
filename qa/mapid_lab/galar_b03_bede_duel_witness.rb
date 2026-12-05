# Exact lifecycle of a single disposable battle; no engine dependency.
module BlueBedeDuelWitness
  class Outcome
    attr_reader :commands
    def initialize(goal)
      raise ArgumentError,"invalid expected decision" unless [1,2].include?(goal)
      @goal=goal
      @phase=:new
      @commands=0
    end
    def check(ok,why); raise why unless ok; end
    def started(battle,owner)
      check(@phase==:new && battle && owner.equal?(true),"missing or repeated owned battle scene")
      @battle=battle
      @phase=:begun
    end
    def command(battle)
      check(@phase==:begun && battle.equal?(@battle) && @commands<24,"invalid/stalled native command")
      @commands+=1
    end
    def graphics(battle,decision,engine)
      check(@phase==:begun && battle.equal?(@battle) && @commands>0 && decision==@goal && engine==@goal,
            "incorrect graphical/engine result")
      @phase=:graphical
    end
    def callback(decision,canlose)
      check(@phase==:graphical && decision==@goal && canlose.equal?(true),"wrong after-battle/blackout result")
      @phase=:after
    end
    def returned(raw)
      check(@phase==:after && raw.is_a?(Integer) && raw==@goal,"unexpected raw TrainerBattle result")
      @phase=:ended
      raw
    end
  end
end
