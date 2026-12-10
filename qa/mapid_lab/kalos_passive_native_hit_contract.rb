# Synthetic callback boundary; never constructs a game or Battle from stock.
require "json"
require_relative "KalosPassiveNativeHit"
class Battle
  State=Struct.new(:critical,:calcDamage,:hpLost)
  class Battler
    attr_accessor :hp, :ability_id, :damageState
    attr_reader :index,:species,:totalhp,:stages
    def initialize(index,species,hp,total,ability)
      @index,@species,@hp,@totalhp,@ability_id=index,species,hp,total,ability
      @stages={ATTACK:-1,SPECIAL_ATTACK:0,DEFENSE:0,SPECIAL_DEFENSE:0}
      @damageState=State.new(false,0,0)
    end
    def hasActiveAbility?(id); @ability_id==id; end
    def pbProcessMoveHit(move,user,targets)
      targets.each do |target|
        move.pbCalcDamage(user,target)
        if move.mode==:wrong_state
          target.damageState.calcDamage+=1
        elsif move.mode==:calc_only
          next
        end
        move.pbInflictHPDamage(target)
      end
    end
  end
  class Move
    attr_accessor :mode
    attr_reader :id
    def initialize(move,crit,mode)
      @id,@crit,@mode=move,crit,mode
      @calcType=(move==:VINEWHIP ? :GRASS : :NORMAL)
    end
    def pbCalcDamage(user,target)
      target.damageState.critical=@crit
      target.damageState.calcDamage=19
      target.damageState.hpLost=[19,target.hp].min
    end
    def pbInflictHPDamage(target)
      target.hp-=target.damageState.hpLost
      target.hp+=1 if mode==:hp_mismatch
    end
  end
  attr_reader :battlers
  def initialize
    @battlers=[Battler.new(0,:FROAKIE,15,24,:TORRENT),Battler.new(1,:BULBASAUR,3,17,:OVERGROW)]
  end
end
def check(expected,msg)
  abort("passive trace fixture: "+msg) unless expected
end

def execute(mode,crit=true)
  battle=Battle.new
  tap=[]
  witness=KalosPassiveNativeHit::Witness.new(battle,->(*a) { tap << a })
  trace=TracePoint.new(:call,:return) { |t| witness.observe(t) }
  receiver=battle.battlers[1]
  target=battle.battlers[0]
  move=Battle::Move.new(:VINEWHIP,crit,mode)
  trace.enable do
    if mode==:wrong_participants
      receiver.pbProcessMoveHit(move,receiver,[Battle::Battler.new(0,:FROAKIE,15,24,:TORRENT)])
    elsif mode==:outside_move
      move.pbCalcDamage(receiver,target)
      move.pbInflictHPDamage(target)
    else
      receiver.pbProcessMoveHit(move,receiver,[target])
    end
  end
  [tap,target.hp]
end
normal,hp=execute(:legitimate)
hit=normal.dig(0,1)
check(hp==0 && normal.size==1 && normal[0][0]==:hit &&
      [hit[:source],hit[:target],hit[:move],hit[:source_species],hit[:target_species]]==[1,0,:VINEWHIP,:BULBASAUR,:FROAKIE] &&
      [hit[:target_hp_before],hit[:target_hp_after],hit[:calc_damage],hit[:hp_loss]]==[15,0,19,15] &&
      hit[:critical] && hit[:overgrow_ready] && hit[:type]==:GRASS && hit[:stages]==[-1,0,0,0],
      "legitimate attributed hit not preserved (computed is deliberately not applied damage)")
noncritical,_=execute(:legitimate,false)
check(noncritical.dig(0,1,:critical)==false,"observer conflated critical with noncritical")
expected={wrong_state:"inflict_state_drift",wrong_participants:"unknown_move_process_scope",
           calc_only:"unfinished_hit",hp_mismatch:"applied_hp_disagrees"}
expected.each do |mode,reason|
  tap,_=execute(mode)
  check(tap==[[:unattributed,reason]],"wrong attribution admitted: "+mode.to_s)
end
tap,_=execute(:outside_move)
check(tap.empty?,"residual/outside frame falsely attributed")
puts "MAPID_WINDOWS_KALOS_PASSIVE_HIT_CONTRACT_OK "+JSON.generate(
  exact_applied_hit:true,critical_pair:true,negative_cases:expected.size+1,
  engine_fixture:true,native:false,game_mutated:false,windows_started:false)
