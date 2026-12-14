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

require_relative "../scripts/regions/GalarKabuMissionHost"
require_relative "../scripts/regions/GalarKabuStockContest"
class Battle
  attr_accessor :party2
end
class NPCTrainer
  attr_accessor :trainer_type,:name,:party
  def able_pokemon_count;2;end
end
module GameData
  CombatPokemon=Struct.new(:species,:level,:gender)
  class Trainer
    attr_reader :id
    def initialize(type,name,v)
      @id=[type,name,v]
    end
    def self.try_get(type,name,v);new(type,name,v);end
    def items;[];end
    def to_trainer
      t=NPCTrainer.new(4201)
      t.trainer_type,t.name=id.first(2)
      t.party=[CombatPokemon.new(:ROLYCOLY,24,0),CombatPokemon.new(:GROWLITHE,24,0)]
      t
    end
  end
end
module BattleCreationHelperMethods
  def self.prepare_battle(b);:prepare_success;end
  def self.after_battle(out,can_lose)
    raise "single encounter leaked a partner to stock auto-heal" if $PokemonGlobal.partner
    $observed_aftermath=[out,can_lose]
    :aftermath_success
  end
end
class WildBattle
  def self.start_core(wild)
    raise "unexpected stock rule" unless $game_temp.battle_rules=={"size"=>"2v1","outcomeVar"=>4720}
    t,name,id,party=$PokemonGlobal.partner
    ally=NPCTrainer.new(id)
    ally.trainer_type=t;ally.name=name;ally.party=party
    b=Battle.new($player,ally)
    b.party2=[$native_mismatch ? Pokemon.new(wild.species,wild.level) : wild]
    BattleCreationHelperMethods.prepare_battle(b)
    target=Battle::Battler.new(b,wild,1)
    if $test_result==:capture
      b.pbThrowPokeBall(wild,true)
      b.decision=4
    else
      actor=Battle::Battler.new(b,Pokemon.new(:TORKOAL,24),$test_result==:rival ? 2 : 0)
      actor.pbProcessMoveHit(:full,actor,[target],0,false)
      b.decision=1
    end
    BattleCreationHelperMethods.after_battle(b.decision,false)
    b.decision
  end
end
def pbGenerateWildPokemon(sp,lv);Pokemon.new(sp,lv);end
def setBattleRule(k,v=nil)
  if k=="2v1"
    $game_temp.battle_rules["size"]=k
  elsif k=="outcomeVar"
    $game_temp.battle_rules[k]=v
  end
end
meta=Struct.new(:partner).new
$PokemonGlobal=meta
$game_map=Struct.new(:map_id).new(7300)
$game_temp=Struct.new(:battle_rules,:in_battle,:player_transferring) do
  def clear_battle_rules;battle_rules.clear;end
end.new({},false,false)
$game_system=Struct.new(:map_interpreter).new(Object.new)
who=[$PokemonGlobal,$player,$player.id,711].freeze
m=BlueGalarKabuStockContest
op=->{who}
gate=true
d=m.prepare(armed:->{gate},owner:op,attest_contact:->(*){true},attest_trainer:->(*){true},outcome_variable:4720)
ck(m.publish!(d))
req=->{ {scope: :kabu_fire_challenge, map:7300, owner:$player.id,starter:711,actor: :vulpix,event:7361,
  species: :VULPIX,level:24,callback_nonce:Object.new,interpreter:$game_system.map_interpreter,
  require_competing_trainer:true,retain_actual_capture:true}.freeze }
[[:capture,:player_caught,4],[:player,:player_knockout,1],[:rival,:competing_trainer_knockout,1]].each do |mode,expect,stock_code|
  $test_result=mode
  cur=req.call
  got=m.call(cur)
  ck(got&&got[:outcome]==expect&&got[:battle_size]==[2,1]&&got[:wild_object].is_a?(Pokemon))
  ck(m.verify(cur,got,who)&&!m.verify(cur,got,who))
  ck(meta.partner.nil?&&$game_temp.battle_rules.empty?&&$observed_aftermath==[stock_code,false])
end
$native_mismatch=true
ck(m.call(req.call).nil?&&meta.partner.nil?&&$game_temp.battle_rules.empty?)
$native_mismatch=false
foreign=[:OLD,"Other trainer",100,[]]
meta.partner=foreign
ck(m.call(req.call).nil?&&meta.partner.equal?(foreign))
meta.partner=nil
gate=false
ck(m.call(req.call).nil?)
puts "MAPID_GALAR_G03_KABU_STOCK_DRIVER_FIXTURE_OK restores_partner=true one_result=true no_stock_heal=true targeting_unimplemented=true native=false"
