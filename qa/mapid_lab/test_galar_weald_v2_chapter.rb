# frozen_string_literal: true
# This test uses fake snapshots/callbacks, not a mounted world or native battles.
module RPG
  Map=Struct.new(:width,:height,:events,:encounters)
  EventCommand=Struct.new(:code,:indent,:parameters)
  class Event
    attr_accessor :x,:y,:id,:name,:pages
    def initialize(x,y)
      @x,@y,@pages=x,y,[Page.new]
    end
    class Page
      attr_accessor :trigger,:through,:graphic,:list,:condition
      Graphic=Struct.new(:character_name,:direction)
      Condition=Struct.new(:self_switch_valid,:self_switch_ch)
      def initialize; @graphic=Graphic.new; @condition=Condition.new; end
    end
  end
end
module PBMoveRoute; LEFT=2; end
module GameData
  module Item
    def self.try_get(item); item==:POKEBALL; end
  end
end
module BlueRegions
  def self.snapshot; {"current"=>"GALAR"}; end
end
module BlueGalarApprovedOpening
  def self.starter_receipt; {owner_id:81,personal_id:147}; end
end
module BlueGalarFirstHopBattle
  class << self; attr_accessor :ready; end
  def self.completion_receipt; {owner_id:81,starter_personal_id:147,decision:2} if ready; end
end
module BlueGalarWealdDoor
  def self.allowed?(*); BlueGalarFirstHopBattle.ready; end
end
module BlueGalarWealdBattleRuntime
  class << self; attr_accessor :result,:attest; end
  def self.configure!(revision:,attest:,appearance:); self.attest=attest; end
  def self.encounter(i,key)
    raise "non-whitelisted encounter" unless attest.call(key,$game_map,i.get_self,i,BlueGalarApprovedOpening.starter_receipt)
    result
  end
  def self.fog(i); encounter(i,:fog); end
end
module EventHandlers
  @callbacks={}
  def self.add(event,key,proc); @callbacks[[event,key]]=proc; end
  def self.trigger(event,*args); @callbacks.each{|(e,_),p|p.call(*args) if e==event}; end
  def self.size; @callbacks.size; end
end
def pbSEPlay(*); end
def pbMessage(*); end
def _INTL(t,*); t; end
def pbMoveRoute(event,list,wait)
  raise "route must await original native cast" unless list==[2,2,2] && wait
  event.x-=3
end
PkmnPlayer=Struct.new(:id)
FixtureSystem=Struct.new(:map_interpreter)
FixtureTemp=Struct.new(:player_transferring,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction)
FixturePlayer=Struct.new(:x,:y,:direction)
FixtureMap=Struct.new(:map_id,:width,:height,:events,:need_refresh)
FixtureActor=Struct.new(:map_id,:id,:name,:x,:y,:trigger,:character_name,:list)
FixtureInt=Struct.new(:get_self) do
  def initialize(event)
    super(event)
    @list=event.list
  end
  def running?; true; end
end
FixtureBag=Struct.new(:qty,:mode) do
  def quantity(item); qty; end
  def add_all(item,n)
    case mode
    when :full then false
    when :partial then self.qty+=2; false
    else self.qty+=n; true
    end
  end
  def remove_all(item,n); self.qty-=n; true; end
end

load ARGV.fetch(0)
load ARGV.fetch(1)
C=BlueGalarWealdChapter
B=BlueGalarWealdEventBlueprint

def check(ok,error); raise error unless ok; end
def rejected
  begin
    yield
  rescue ArgumentError
    return true
  end
  false
end
loaded=ARGV[2]
check(B.verify_cast(loaded),"pinned stock cast provenance failed") if loaded
sizes=C::SIZE.to_h
raw=sizes.to_h{|id,(w,h)|[id,RPG::Map.new(w,h,{},[])]}
verify=proc{|m,map,rev|C::SIZE[m]==[map.width,map.height] && rev==C::REVISION}
roles=proc{|m,x,y|[[7000,0,30],[7000,0,29],[7022,49,66]].include?([m,x,y]) ? :sealed : :dry}
staged=B.overlay(raw,verify_map:verify,passable_role:roles)
check(raw.values.all?{|m|m.events.empty?},"mutated preimage map")
check(staged.transform_values{|m|m.events.size}=={7000=>2,7021=>1,7022=>10},"wrong fixture count")
check(EventHandlers.size==0,"blueprint mounted live callbacks")
check(rejected{B.overlay(raw,verify_map:verify,passable_role:proc{|*|:dry})},"opened cardinal cap")
raw[7022].events[7201]=RPG::Event.new(39,65)
check(rejected{B.overlay(raw,verify_map:verify,passable_role:roles)},"occupied event replaced")
raw[7022].events.clear
@staged=staged
$game_self_switches={}
$player=PkmnPlayer.new(81)
$PokemonGlobal=Object.new
$game_temp=FixtureTemp.new(false)
$game_player=FixturePlayer.new
$game_system=FixtureSystem.new
$bag=FixtureBag.new(2,:normal)
C.attach!(revision:C::REVISION,verify_map:proc{|m,r|r==C::REVISION && C::SIZE[m.map_id]==[m.width,m.height]},
  appearance:proc{|_|:ZACIAN},recover_at:proc{|m,p|m.map_id==7021 && [p.x,p.y]==[14,12]})

def load_map(id)
  w,h=C::SIZE.fetch(id)
  events=@staged[id].events.transform_values do |e|
    page=e.pages.reverse.find{|p|!p.condition.self_switch_valid || $game_self_switches[[id,e.id,p.condition.self_switch_ch]]}
    FixtureActor.new(id,e.id,e.name,e.x,e.y,page.trigger,page.graphic.character_name,page.list)
  end
  FixtureMap.new(id,w,h,events,false)
end
def initialize_contact(key)
  m,id,_,_,stand,_,face,=C::CONTACT.fetch(key)
  $game_map=load_map(m)
  $game_player.x,$game_player.y=*stand
  $game_player.direction=face || 2
  FixtureInt.new($game_map.events.fetch(id)).tap{|i|$game_system.map_interpreter=i}
end
def transfer(i,k,landing: true,leave: true,arrive: true)
  old=$game_map
  _,mid,x,y,dir,=C::DEST.fetch(k)
  target=load_map(mid)
  $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=mid,x,y,dir
  EventHandlers.trigger(:on_leave_map,mid,target) if leave
  $game_map=target
  EventHandlers.trigger(:on_enter_map,old.map_id) if arrive # occurs before moveto
  check(C.read_weald($PokemonGlobal).nil?,"receipt emitted before native arrival")
  $game_player.x,$game_player.y,$game_player.direction=x,y,dir if landing
  C.finish!(i,k)
end

i=initialize_contact(:chase)
BlueGalarFirstHopBattle.ready=false
check(!C.arm!(i,:in),"entered before Hop")
BlueGalarFirstHopBattle.ready=true
check(!C.arm!(i,:in) && $game_self_switches[[7000,7210,"A"]],"chase not distinct from entry")
check(C.arm!(i,:in),"rescue pursuit did not unlock entry")
check(!transfer(i,:in,leave:false),"fake transfer authorized without leave")
i=initialize_contact(:chase)
check(C.arm!(i,:in) && transfer(i,:in),"native-shaped entry rejected")
wrong=initialize_contact(:rookidee)
check(C.beat!(wrong,:rookidee)==:not_ready,"skipped step accepted")
i=initialize_contact(:first)
BlueGalarWealdBattleRuntime.result=:loss_retry
check(C.beat!(i,:first)==:retry,"loss progressed")
BlueGalarWealdBattleRuntime.result=:fled
check(C.beat!(i,:first)==:advanced,"ordinary flee rejected")
check(C.beat!(i,:first)==:not_ready,"replayed encounter")
i=initialize_contact(:exit)
check(C.arm!(i,:out) && transfer(i,:out) && !C.read_weald($PokemonGlobal),"voluntary exit became rescue")
i=initialize_contact(:chase)
check(C.arm!(i,:in) && transfer(i,:in),"reentry failed")
[:bridge,:rookidee,:cry_one,:second,:cry_two].each do |key|
  i=initialize_contact(key)
  BlueGalarWealdBattleRuntime.result=:won
  check(C.beat!(i,key)==:advanced,"good ordering bad #{key}")
end
i=initialize_contact(:rescue)
check(!C.arm!(i,:rescue),"invisible Leon rescue before fog")
i=initialize_contact(:fog)
BlueGalarWealdBattleRuntime.result=:not_completed
check(C.beat!(i,:fog)==:retry,"aborted fog accepted")
BlueGalarWealdBattleRuntime.result=:fog_disperse
check(C.beat!(i,:fog)==:advanced && $game_self_switches[[7022,7211,"A"]],"authored actor not shown")
i=initialize_contact(:rescue)
check(C.arm!(i,:rescue),"authentic rescue rejected")
check(!transfer(i,:rescue,landing:false),"enter hook alone emitted receipt")
i=initialize_contact(:rescue)
check(C.arm!(i,:rescue) && transfer(i,:rescue),"full rescue failed")
proof=C.read_weald($PokemonGlobal)
check(proof=={schema:1,milestone:C::RETURN,owner_id:81,starter_personal_id:147},"wrong receipt")
check(!C.read_weald(Object.new) && !C.read_mom($PokemonGlobal),"cross-slot/early Mom receipt")
i=initialize_contact(:mom)
$bag.mode=:full
check(C.mother!(i)==:bag_refused && $bag.qty==2 && !C.read_mom($PokemonGlobal),"full bag wrote state")
$bag.mode=:partial
begin
  C.mother!(i)
  raise "partial add accepted"
rescue RuntimeError=>e
  raise unless e.message.include?("changed count")
end
check($bag.qty==2 && !C.read_mom($PokemonGlobal),"partial add was not rolled back")
$bag.mode=:normal
check(C.mother!(i)==:granted && $bag.qty==7,"five-ball grant failed")
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
check(C.read_weald($PokemonGlobal)==proof && C.read_mom($PokemonGlobal)[:milestone]==C::MOM,"persisted receipts differ")
check(C.mother!(i)==:already_granted && $bag.qty==7,"grant duplicated after synthetic reopen")
puts "MAPID_GALAR_WEALD_CHAPTER_BLUEPRINT_OK fixture=true mounted=false native_story=false"
