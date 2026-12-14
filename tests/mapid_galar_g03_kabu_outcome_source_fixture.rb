require_relative "../scripts/regions/GalarKabuOutcomeWitness"
Pokemon=Struct.new(:species,:level)
NPCTrainer=Struct.new(:id)
class Battle
  attr_reader :player
  attr_accessor :decision
  def initialize(player,partner,enemies=1)
    @player=[player,partner]
    @enemies=enemies
    @caughtPokemon=[]
    @decision=0
  end
  def pbSideSize(side);side==0 ? 2 : @enemies;end
  def pbOwnedByPlayer?(index);index==0;end
  def pbGetOwnerFromBattlerIndex(index);index==2 ? player[1] : nil;end
  def pbThrowPokeBall(pkmn,success)
    @caughtPokemon<<pkmn if success
    :throw_animation
  end
  Damage=Struct.new(:unaffected,:substitute,:hpLost)
  class Battler
    attr_accessor :pokemon,:index,:hp,:damageState
    def initialize(b,p,i)
      @battle,@pokemon,@index=b,p,i
      @hp=10
      @damageState=Damage.new(false,false,0)
    end
    def pbProcessMoveHit(move,_user,targets,_count,_skip)
      return false unless [:full,:chip].include?(move)
      targets.each do |t|
        d=move==:full ? t.hp : 1
        t.hp-=d
        t.damageState.hpLost=d
      end
      :stock_resolved
    end
  end
end
$player=NPCTrainer.new(600)
rival=NPCTrainer.new(601)
proof=BlueGalarKabuOutcomeWitness
def ck(r);raise "Kabu witness did not preserve the stock distinction" unless r;end
fight=-> {
  battle=Battle.new($player,rival)
  wild=Pokemon.new(:VULPIX,24)
  [battle,wild,Battle::Battler.new(battle,wild,1)]
}
seal=true
attest=->(*){seal}
[0,2].zip([:player_knockout,:competing_trainer_knockout]).each do |i,expected|
  b,w,slot=fight.call
  hit=proof.bind_live!(b,w,$player,rival,attest)
  ck(hit&&!proof.bind_live!(b,w,$player,rival,attest))
  actor=Battle::Battler.new(b,Pokemon.new(:ROLYCOLY,24),i)
  ck(actor.pbProcessMoveHit(:full,actor,[slot],0,false)==:stock_resolved)
  b.decision=1
  ck(hit.finish!(1)==expected&&!hit.finish!(1))
end
b,w,_=fight.call
rec=proof.bind_live!(b,w,$player,rival,attest)
ck(b.pbThrowPokeBall(w,false)==:throw_animation)
ck(b.pbThrowPokeBall(Pokemon.new(w.species,w.level),true)==:throw_animation)
ck(b.pbThrowPokeBall(w,true)==:throw_animation)
b.decision=4
ck(rec.finish!(4)==:player_caught)
b,w,t=fight.call
rec=proof.bind_live!(b,w,$player,rival,attest)
t.hp=0 # Indirect faint never counts.
b.decision=1
ck(rec.finish!(1).nil?)
b,w,_=fight.call
rec=proof.bind_live!(b,w,$player,rival,attest)
b.decision=3
ck(rec.finish!(3)==:fled)
b,w,_=fight.call
rec=proof.bind_live!(b,w,$player,rival,attest)
b.decision=2
ck(rec.finish!(1).nil?)
ck(!proof.bind_live!(Battle.new($player,rival,2),w,$player,rival,attest))
seal=false
ck(!proof.bind_live!(Battle.new($player,rival),w,$player,rival,attest))
puts "MAPID_GALAR_G03_KABU_OUTCOME_WITNESS_FIXTURE_OK direct=true rival=true captures=true indirect=false native=false"
