# headless UI/bag/slot fixtures with three exact GNU Ruby-reparsed battle loop methods
module PBDebug
  def self.log(*); end
  def self.log_header(*); end
  def self.logonerr; yield; end
end
def _INTL(text,*); text; end
def setBattleRule(*rules); $game_temp.battle_rules[:runtime]=rules; end
def pbFadeOutIn; yield; end
def pbSceneStandby; yield; end
Color=Struct.new(:red,:green,:blue,:alpha)
Sprite=Struct.new(:visible,:opacity,:color)

module EventHandlers
  @callbacks={}
  def self.add(name,key,proc); @callbacks[[name,key]]=proc; end
  def self.remove(name,key); @callbacks.delete([name,key]); end
  def self.trigger(name,*args); @callbacks.each{|(n,_),p|p.call(*args) if n==name}; end
  def self.empty?; @callbacks.empty?; end
end

module GameData
  module Species
    def self.exists?(s); [:SKWOVET,:ROOKIDEE,:ZACIAN,:ZAMAZENTA].include?(s); end
  end
end
module BlueRegions
  def self.snapshot; { "current"=>"GALAR" }; end
end
module BlueGalarApprovedOpening
  def self.starter_receipt; {owner_id:42,personal_id:96}; end
end
module BlueGalarFirstHopBattle
  def self.completion_receipt; {owner_id:42,starter_personal_id:96,decision:2}; end
end

class Pokemon
  attr_accessor :name,:hp,:items,:ability,:personalID,:owner,:pp
  def initialize(species,_level)
    @name,@hp,@items,@ability,@pp=species.to_s,16,[],nil,6
    @owner=Struct::GalarWealdOwnFixture.new(42)
    @personalID=96
  end
  def able?; hp>0; end
end
Struct.new("GalarWealdOwnFixture",:id)
Player=Struct.new(:id,:party)
GameMap=Struct.new(:map_id,:events)
GamePlayer=Struct.new(:x,:y)
E=Struct.new(:name,:x,:y,:trigger)
SystemState=Struct.new(:map_interpreter)
Global=Struct.new(:partner)
Temp=Struct.new(:battle_rules) do
  def clear_battle_rules; battle_rules.clear; end
end
I=Struct.new(:get_self) do
  def running?; true; end
end

class Scene
  attr_reader :finished,:phases,:sprites
  def initialize
    @sprites={"dataBox_1"=>Sprite.new(true,255,nil),"pokemon_1"=>Sprite.new(true,255,nil)}
    @phases=0
    @finished=[]
  end
  def pbStartBattle(_battle); end
  def pbBeginAttackPhase; @phases+=1; end
  def pbBeginCommandPhase; end
  def pbEndBattle(d); @finished<<d; end
end
class Battle
  class BattleAbortedException < Exception; end
  attr_accessor :internalBattle
  attr_reader :scene,:damage,:shown,:decision,:party_live,:foe
  def initialize(scene,party,foe,player,opponent)
    @scene,@party_live,@foe,@player,@opponent=scene,party,foe,player,opponent
    @choices=[[]]
    @sideSizes=[1,1]
    @decision=0
    @debug=false
    @peer=Object.new
    def @peer.pbOnStartingBattle(*); end
    @damage=0
    @shown=[]
  end
  def pbEnsureParticipants; raise "borrowed real party reference" if @party_live.equal?($player.party); end
  def pbParty(i); i==0 ? @party_live : @foe; end
  def wildBattle?; true; end
  def trainerBattle?; false; end
  def pbStartBattleCore; @scene.pbStartBattle(self); pbBattleLoop; end
  def pbCommandPhase
    @scene.pbBeginCommandPhase
    c=BattleCreationHelperMethods.input.shift
    pbAbort unless c
    c.each do |cmd|
      case cmd
      when :run  then raise "run consumed" if pbRunMenu(0)
      when :bag  then raise "bag applied" if pbItemMenu(0,true)
      when :swap then raise "switch applied" if pbPartyMenu(0)
      when :fight then pbFightMenu(0)
      when :forced then @choices[0]=[:UseMove]  # same tuple, no originating UI selection
      else raise "unexpected test command"
      end
    end
  end
  def pbFightMenu(i); @choices[i]=[:UseMove]; true; end
  def pbAttackPhase; @damage+=1; end
  def pbEndOfRoundPhase; @damage+=1; end
  def pbEndOfBattle; raise "stock end should not count this as battle"; end
  def pbDisplay(s); @shown << s; end
end

module BattleCreationHelperMethods
  class << self
    attr_accessor :input,:scene,:battle,:skip
  end
  def self.skip_battle?; skip==true; end
  def self.create_battle_scene; self.scene=Scene.new; end
  def self.prepare_battle(b); self.battle=b; end
end
class WildBattle
  class << self
    attr_accessor :mode,:args,:rules
  end
  def self.start_core(*args)
    self.args=args
    self.rules=$game_temp.battle_rules[:runtime]
    case mode
    when :silent then return 1
    when :twice then EventHandlers.trigger(:on_start_battle); EventHandlers.trigger(:on_start_battle)
    else EventHandlers.trigger(:on_start_battle)
    end
    if mode==:change_slot
      $player=Player.new(51,[])
      EventHandlers.trigger(:on_end_battle,1,false)
      return 1
    end
    if mode==:error
      raise "native exception fixture"
    end
    result={win:1,loss:2,fled:3,catch:4,aborted:0,twice:1,bad_result:1}.fetch(mode)
    EventHandlers.trigger(:on_end_battle,(mode==:bad_result ? 3 : result),false)
    result
  end
end

load File.expand_path(ARGV.fetch(0))
load File.expand_path(ARGV.fetch(1))
R=BlueGalarWealdBattleRuntime

def assert(ok,message)
  raise message unless ok
end
def seed(key)
  id,name,(x,y),=R::E.fetch(key)
  event=E.new(name,x,y,1)
  interpreter=I.new(event)
  $game_system=SystemState.new(interpreter)
  $game_map=GameMap.new(7022,{id=>event})
  $game_player=GamePlayer.new(x,y)
  $player=Player.new(42,[Pokemon.new(:SOBBLE,8)])
  $PokemonGlobal=Global.new(nil)
  $game_temp=Temp.new({})
  $DEBUG=false
  interpreter
end

i=seed(:first)
assert(R.encounter(i,:first)==:not_ready,"detached default not locked")
approved=:first
R.configure!(revision:R::ART,
  attest:proc{|key,map,event,who,s|key==approved && map.map_id==7022 && event.equal?(who.get_self) && s[:personal_id]==96},
  appearance:proc{|_|:ZACIAN})
[:first,:rookidee,:second].each do |u|
  approved=u
  i=seed(u)
  species,level=R::E.fetch(u)[3,2]
  {win: :won,fled: :fled,loss: :loss_retry,catch: :not_completed,aborted: :not_completed,
   silent: :not_completed,twice: :not_completed,bad_result: :not_completed}.each do |engine,out|
    WildBattle.mode=engine
    assert(R.encounter(i,u)==out,"wrong native observation mapping #{u}/#{engine}")
    assert(WildBattle.args==[species,level],"wrong encounter roster")
    assert(WildBattle.rules.include?("disablePokeBalls") && WildBattle.rules.include?("canRun") &&
      !WildBattle.rules.include?("noExp"),"ordinary rules incorrect")
    assert(EventHandlers.empty? && $game_temp.battle_rules.empty?,"temporary native state leaked")
  end
end
approved=:first
i=seed(:first)
assert(R.encounter(I.new(i.get_self),:first)==:not_ready,"outside interpreter accepted")
$game_player.x+=1
assert(R.encounter(i,:first)==:not_ready,"outside position accepted")
$game_player.x-=1
i.get_self.trigger=0
assert(R.encounter(i,:first)==:not_ready,"wrong event trigger accepted")
i.get_self.trigger=1
$game_temp.battle_rules[:preexisting]=true
assert(R.encounter(i,:first)==:not_ready && $game_temp.battle_rules[:preexisting],"existing rules polluted")
$game_temp.clear_battle_rules
BattleCreationHelperMethods.skip=true
assert(R.encounter(i,:first)==:not_ready,"skipped battle accepted")
BattleCreationHelperMethods.skip=false
WildBattle.mode=:change_slot
assert(R.encounter(i,:first)==:not_completed && EventHandlers.empty?,"cross-slot victory accepted")
i=seed(:first)
WildBattle.mode=:error
begin
  R.encounter(i,:first)
  raise "unexpected exception state"
rescue RuntimeError=>err
  raise unless err.message=="native exception fixture"
end
assert(EventHandlers.empty? && $game_temp.battle_rules.empty?,"engine exception leaked observer")

approved=:fog
i=seed(:fog)
normal_player=$player
mon=normal_player.party.first
BattleCreationHelperMethods.input=[[:run,:bag,:swap,:fight],[:run,:fight],[:fight]]
assert(R.fog(i)==:fog_disperse,"three submitted Fight choices did not finish real stock loop")
b=BattleCreationHelperMethods.battle
assert(b.weald_finished? && b.decision==0 && b.damage==0 && b.shown.size==8,"invalid fog terminal result")
assert(b.scene.phases==3 && b.scene.finished==[0],"real attack/end calls not exactly three/one")
assert(b.party_live.first!=mon && mon.hp==16 && mon.pp==6 && mon.items.empty?,"original party mutated")
assert(b.foe.first.name=="???" && b.scene.sprites["dataBox_1"].opacity==0,"appearance disclosed")
assert(EventHandlers.empty? && $game_temp.battle_rules.empty?,"fog registered shared handler or leaked rules")
other=Battle.new(Scene.new,[],[],[],nil)
other.pbAttackPhase
assert(other.damage==1,"unrelated battle patched")
BattleCreationHelperMethods.input=[[:run],[:fight]]
assert(R.fog(i)==:not_completed,"denied Run consumed a turn")
BattleCreationHelperMethods.input=[[:fight],[:fight],[:forced]]
assert(R.fog(i)==:not_completed,"non-user forced choice satisfied fog")
BattleCreationHelperMethods.input=[[:fight],[:fight]]
assert(R.fog(i)==:not_completed,"abort after two turns advanced")
assert(EventHandlers.empty? && $game_temp.battle_rules.empty?,"aborted fog leaked state")
puts "MAPID_GALAR_WEALD_BATTLE_ADAPTER_HEADLESS_OK exact_loop=true accepted_fight=3 engine_ui=false world_mounted=false"
