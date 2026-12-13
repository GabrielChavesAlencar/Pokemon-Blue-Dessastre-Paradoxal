# G01I contract tests. ALL room event IDs/coordinates and the Center identity
# below are fake test placements. Only the sealed exterior caps are provenance.
require "open3"
require "base64"
require_relative "../../scripts/regions/GalarApprovedOpening"
require_relative "../../scripts/regions/GalarWedgehurstChapter"
I=BlueGalarWedgehurstChapter
B=BlueGalarApprovedOpening
SH="f"*64
MAPS={
  r01:{id:7011,size:[30,26],sha256:"a"*64},
  town:{id:7001,size:[56,47],sha256:"b"*64},
  lab:{id:7024,size:[12,16],sha256:"c"*64},
  center:{id:7998,size:[12,16],sha256:"d"*64},
  r02:{id:7012,size:[52,42],sha256:"e"*64},
  magnolia:{id:7025,size:[12,16],sha256:"f"*64}
}.freeze
def c(id,x,y,sx,sy,f); {id:id,xy:[x,y],approach:[sx,sy],facing:f}; end
def edge(bind,to)
  {depart:bind[:approach],arrive:to,facing:bind[:facing],contact:bind}
end
EDGES = {
 from_route1:{depart:[17,-1],arrive:[16,46],facing:8,contact:nil},
 back_route1:{depart:[16,47],arrive:[17,0],facing:2,contact:nil},
 to_lab:edge(c(11,10,10,10,11,8),[3,8]),
 from_lab:edge(c(12,3,9,3,8,2),[10,11]),
 to_center:edge(c(13,7,7,7,8,8),[8,10]),
 from_center:edge(c(14,8,11,8,10,2),[7,8]),
 to_route2:edge(c(15,55,5,54,5,6),[8,40]),
 from_route2:edge(c(16,8,41,8,40,2),[54,5]),
 to_magnolia:edge(c(17,42,11,42,12,8),[6,9]),
 from_magnolia:edge(c(18,6,10,6,9,2),[42,12])
}.freeze
ACTORS = {sonia:c(81,2,2,2,3,8),hop:c(82,4,4,4,5,8)}.freeze
E=Struct.new(:name,:map_id,:x,:y,:trigger,:list)
M=Struct.new(:map_id,:width,:height,:events,:sha)
P=Struct.new(:x,:y,:direction)
T=Struct.new(:id,:pokedex,:has_pokedex)
G=Struct.new(:map_interpreter)
class Interpreter
  def initialize(ev,exact)
    @event=ev
    @list=exact ? ev.list : ev.list.dup
  end
  def running?;true;end
  def get_self;@event;end
end
class Dex
  attr_reader :seen,:owned,:journal
  attr_accessor :bad
  def initialize(had=false)
    @flags=[true,false,had,false]
    @seen={ROOKIDEE:true}
    @owned={GROOKEY:true}
    @journal=[]
  end
  def dexes_count;@flags.length;end
  def unlocked?(i);@flags[i]==true; end
  def unlock(i)
    # Essentials's outside-range fallback can unlock the National Dex.
    @journal<<[:unlock,i]
    i=@flags.length-1 if i<0 || i>=@flags.length
    @flags[i]=true
    if @bad==:changes_national && i==1;@flags[-1]=true;end
  end
  def lock(i)
    @journal<<[:lock,i]
    @flags[i]=false
  end
  def flags;@flags.dup;end
end
def check(yes,info);raise info unless yes;end
def bad(why,type=ArgumentError)
  begin
    yield
  rescue type
    return
  end
  raise "unexpected: #{why}"
end
def event(role,bind,name)
  m=$fixture_maps.fetch(role)
  m.events[bind[:id]]=E.new(name,m.map_id,*bind[:xy],0,[Object.new,Object.new])
end
def fixtures
  $fixture_maps=MAPS.to_h { |k,s| [k,M.new(s[:id],*s[:size],{},s[:sha256])] }
  EDGES.each do |name,s|
    role=I::TRANSITIONS.fetch(name)[0]
    event(role,s[:contact],"GALAR_G01I_#{name.to_s.upcase}") if s[:contact]
  end
  ACTORS.each do |name,s|
    role,n=I::ACTORS.fetch(name);event(role,s,n)
  end
  $game_map=$fixture_maps[:r01]
end
def make(idx:1,manifest:EDGES,art:true,dex_ok:true)
  I.const_get(:Contract).new(maps:MAPS,transitions:manifest,actors:ACTORS,dex_index:idx,dex_sha256:SH,
    attest_map: proc { |map,role,sha| art && map.equal?($fixture_maps[role]) && sha==map.sha },
    attest_dex: proc { |role,j,sha| dex_ok && role==:galar && j==idx && sha==SH },
    read_weald: proc { |meta| meta.instance_variable_get(:@fixture_weald) })
end
def new_slot(had:false)
  $player=T.new(5420,Dex.new(had),had)
  $PokemonGlobal=Object.new
  fixtures
end
def select(role,bind,exact:true)
  $game_map=$fixture_maps.fetch(role)
  $game_player=P.new(*bind[:approach],bind[:facing])
  i=Interpreter.new($game_map.events.fetch(bind[:id]),exact)
  $game_system=G.new(i)
  i
end
def departing(c,key,lookalike:false)
  from,to,_,_,kind=I::TRANSITIONS.fetch(key)
  e=EDGES.fetch(key)
  if kind==:border
    $game_map=$fixture_maps.fetch(from)
    $game_player=P.new(*e[:depart],e[:facing])
    i=nil
  else
    i=select(from,e[:contact],exact:!lookalike)
  end
  c.depart!(key,$fixture_maps.fetch(to),i)
end
def landing(c,key,arrive:nil,clone:false)
  from,to,_,_,_=I::TRANSITIONS.fetch(key)
  $game_map=$fixture_maps.fetch(to)
  $game_map=$game_map.dup if clone
  $game_player=P.new(*(arrive || EDGES.fetch(key)[:arrive]),2)
  c.arrived!(MAPS.fetch(from)[:id])
end
def crossing(c,key,stage)
  check(departing(c,key),"failed departure: #{key}")
  check(landing(c,key),"failed arrival: #{key}")
  check(c.stage == stage,"outside stage #{stage} after #{key}")
end
def mark_starter!
  $PokemonGlobal.instance_variable_set(B::STATE_IVAR,{schema:1,phase: :granted,owner_id:$player.id,
    starter:{slot:B::SLOT,species: :GROOKEY,level:5,personal_id:341,owner_id:$player.id}})
end
def mark_weald!(id=341,checkpoint=I::WEALD)
  $PokemonGlobal.instance_variable_set(:@fixture_weald,{schema:1,milestone:checkpoint,
    owner_id:$player.id,starter_personal_id:id})
end
def sonia(c,exact:true)
  c.sonia!(select(:lab,ACTORS[:sonia],exact:exact))
end
def hop(c,&block)
  c.hop_center!(select(:center,ACTORS[:hop]),&block)
end
def to_sonia(c)
  mark_starter!
  mark_weald!
  crossing(c,:from_route1,:arrived_wedgehurst)
  crossing(c,:to_lab,:entered_lab)
end
def to_end(c,decision)
  crossing(c,:from_lab,:exited_lab)
  crossing(c,:to_center,:entered_center)
  check(hop(c){nil}==:interrupted && c.stage==:entered_center,"uncompleted center scene unlocked R02")
  crossing(c,:from_center,:entered_center)
  check(!departing(c,:to_route2),"left unfinished Center then entered R02")
  crossing(c,:to_center,:entered_center)
  check(hop(c){decision}==:resolved && c.stage==:hop_resolved && !c.route2_ready?,"Hop opt-out gates incorrectly")
  check(hop(c){raise "tour repeated"}==:already_resolved,"tour ran twice")
  crossing(c,:from_center,:exited_center)
  check(c.route2_ready?,"R02 not unlocked")
  check(!departing(c,:to_route2,lookalike:true),"forged threshold event")
  crossing(c,:to_route2,:entered_route2)
  crossing(c,:from_route2,:entered_route2)
  crossing(c,:to_route2,:entered_route2)
  crossing(c,:to_magnolia,:arrived_magnolia)
  crossing(c,:from_magnolia,:arrived_magnolia)
  crossing(c,:from_route2,:arrived_magnolia)
  crossing(c,:back_route1,:arrived_magnolia)
  crossing(c,:from_route1,:arrived_magnolia)
end
if ARGV.first=="cold"
  $player,$PokemonGlobal=Marshal.load(Base64.strict_decode64(ARGV.fetch(1)))
  fixtures
  c=make
  expected=ARGV.fetch(2).to_sym
  check(c.stage==expected && $player.pokedex.seen[:ROOKIDEE] && $player.pokedex.owned[:GROOKEY],"cold record contents")
  check(c.route1_wooloo_release? == true && make(dex_ok:false).route1_wooloo_release? == false,
        "cold Sonia receipt lost or detached from the certified regional Dex")
  check(sonia(c)==:already_registered && $player.pokedex.flags[-1]==false,"repeated Sonia in cold read")
  if expected==:arrived_magnolia
    check(c.route2_ready? && hop(c){raise "replayed"}==:already_resolved,"cold optional scene or travel")
  else
    check(!c.route2_ready? && !departing(c,:to_route2),"cold Dex treated as finished center")
  end
  puts "MAPID_GALAR_G01I_COLD_FIXTURE_OK stage=#{expected}"
  exit
end
def cold!(stage)
  payload=Base64.strict_encode64(Marshal.dump([$player,$PokemonGlobal]))
  out,status=Open3.capture2e(RbConfig.ruby,__FILE__,"cold",payload,stage.to_s)
  raise out unless status.success?
  print out
end

check(I.active.nil? && I::REVISIONS.empty?,"an installer was accidentally activated")
bad("missing live revision"){I.configure!("1"*64)}
bad("orthogonal transfer modeled as continuation without event") do
  make(manifest:EDGES.merge(to_route2:{depart:[56,5],arrive:[8,41],facing:6,contact:nil}))
end
bad("stale reverse arrival") do
  make(manifest:EDGES.merge(from_lab:EDGES[:from_lab].merge(arrive:[5,5])))
end
new_slot
c=make
check(c.digest==make.digest,"manifest not deterministic")
check(!departing(c,:from_route1),"fresh game has no authenticated post-Weald origin")
mark_starter!
check(!departing(c,:from_route1),"starter alone is not Weald")
mark_weald!(923)
check(!departing(c,:from_route1),"other starter from another save")
mark_weald!(341,"touched_weald")
check(!departing(c,:from_route1),"entered Weald ≠ finished it")
mark_weald!
check(!landing(c,:from_route1) && c.stage==:awaiting_route1,"direct teleport accepted")
check(departing(c,:from_route1) && !landing(c,:from_route1,clone:true),"lookalike loaded map accepted")
check(departing(c,:from_route1) && !landing(c,:from_route1,arrive:[16,45]),"wrong cap accepted")
check(!landing(c,:from_route1) && c.stage==:awaiting_route1,"one-use handoff reusable")
crossing(c,:from_route1,:arrived_wedgehurst)
check(sonia(c)==:not_ready && $player.pokedex.journal.empty?,"Sonia before actual lab contact")
check(!departing(c,:to_route2),"early lab/center gates bypassed")
crossing(c,:to_lab,:entered_lab)
check(sonia(c,exact:false)==:wrong_scene,"non-native list")
check(sonia(make(idx:3))==:bad_dex && sonia(make(idx:10))==:bad_dex,"National fallback not held")
check(sonia(make(dex_ok:false))==:bad_dex && $player.pokedex.journal.empty?,"unapproved regional Dex")
check(c.route1_wooloo_release? == false,"lab arrival or ordinary Dex opened released flock")
journal=$player.pokedex.journal.dup
$player.pokedex.unlock(1)
$player.has_pokedex=true
check(c.route1_wooloo_release? == false,"manually unlocked Galar Dex mimicked Sonia")
$player.pokedex.lock(1)
$player.has_pokedex=false
$player.pokedex.journal.replace(journal)
$player.pokedex.bad=:changes_national
bad("corrupt adapter changed National",RuntimeError){sonia(c)}
check($player.pokedex.flags==[true,false,false,false] && !$player.has_pokedex && c.stage==:entered_lab,"native flags not restored")
$player.pokedex.bad=nil
check(sonia(c)==:registered && c.stage==:received_dex,"Sonia grant missing")
check($player.has_pokedex && $player.pokedex.flags==[true,true,false,false] &&
      $player.pokedex.seen[:ROOKIDEE] && $player.pokedex.owned[:GROOKEY],"regional Dex clobbered history")
check(c.route1_wooloo_release? == true,"same-slot Sonia action did not release flock")
$player.pokedex.lock(1)
check(c.route1_wooloo_release? == false,"revoked Galar Dex kept flock released")
$player.pokedex.unlock(1)
$player.id += 1
check(c.route1_wooloo_release? == false,"foreign owner inherited flock release")
$player.id -= 1
check(c.route1_wooloo_release? == true,"same owner was not restored")
before=$player.pokedex.journal.dup
check(sonia(c)==:already_registered && before==$player.pokedex.journal,"repeat grant")
cold!(:received_dex)
check(!departing(c,:to_magnolia),"R02 skipped by teleport to Magnolia")
to_end(c,:declined)
cold!(:arrived_magnolia)

new_slot(had:true)
c=make
to_sonia(c)
check(sonia(c)==:registered && $player.has_pokedex && $player.pokedex.flags==[true,true,true,false],"pre-existing Dex ignored")
to_end(c,:explained)
puts "MAPID_GALAR_G01I_WEDGEHURST_CHAPTER_CONTRACT_OK cold_fixture_reads=2 regional_dex=1 national_unlocked=0 center_paths=2 mounted_events=0 native=false"

# The sealed prefix never names the unmounted Center, Route 2 or Magnolia.
# Exact authored geometry only; actor and engine instances remain fixtures.
PREFIX_ROLES=MAPS.slice(:r01,:town,:lab).merge(lab:MAPS.fetch(:lab).merge(size:[30,18])).freeze
PREFIX_EDGES=EDGES.slice(:from_route1,:back_route1).merge(
  to_lab:edge(c(7241,45,35,45,36,8),[14,16]),
  from_lab:edge(c(7242,14,17,14,16,2),[45,36])).freeze
PREFIX_ACTORS={sonia:c(7281,15,8,15,9,8)}.freeze
def prefix_options
  {scope: :sonia_prefix_v1,maps:PREFIX_ROLES,transitions:PREFIX_EDGES,actors:PREFIX_ACTORS,
   dex_index:1,dex_sha256:SH,
   attest_map:proc { |map,role,sha| map.equal?($fixture_maps[role]) && sha==map.sha },
   attest_dex:proc { |role,idx,sha| [role,idx,sha]==[:galar,1,SH] },
   read_weald:proc { |meta| meta.instance_variable_get(:@fixture_weald) }}
end
def prefix
  I.const_get(:Contract).new(**prefix_options)
end
def prefix_cross(contract,key,stage)
  row=PREFIX_EDGES.fetch(key)
  source,dest,_,_,kind=I::TRANSITIONS.fetch(key)
  $game_map=$fixture_maps.fetch(source)
  $game_player=P.new(*row[:depart],row[:facing])
  interpreter=kind==:border ? nil : select(source,row[:contact])
  check(contract.depart!(key,$fixture_maps.fetch(dest),interpreter),"prefix departure #{key}")
  $game_map=$fixture_maps.fetch(dest)
  $game_player=P.new(*row[:arrive],2)
  check(contract.arrived!(PREFIX_ROLES.fetch(source)[:id]) && contract.stage==stage,"prefix arrival #{key}")
end
bad("prefix signed as full") {I.const_get(:Contract).new(**prefix_options.merge(scope: :full))}
bad("prefix received untrusted fourth map") {
  I.const_get(:Contract).new(**prefix_options.merge(maps:PREFIX_ROLES.merge(center:MAPS[:center])))
}
bad("prefix got stale lab warp") {
  I.const_get(:Contract).new(**prefix_options.merge(transitions:PREFIX_EDGES.merge(to_lab:EDGES[:to_lab])))
}
new_slot
$fixture_maps=PREFIX_ROLES.to_h{|k,s|[k,M.new(s[:id],*s[:size],{},s[:sha256])]}
PREFIX_EDGES.each do |k,row|
  event(I::TRANSITIONS.fetch(k)[0],row[:contact],"GALAR_G01I_#{k.to_s.upcase}") if row[:contact]
end
event(:lab,PREFIX_ACTORS.fetch(:sonia),I::ACTORS.fetch(:sonia)[1])
short=prefix
check(short.digest!=make.digest,"prefix attestation reused the full signature")
bad("branch remains unmounted") {I.configure!(short.digest,**prefix_options)}
mark_starter!
mark_weald!
prefix_cross(short,:from_route1,:arrived_wedgehurst)
prefix_cross(short,:to_lab,:entered_lab)
check(short.sonia!(select(:lab,PREFIX_ACTORS[:sonia],exact:false))==:wrong_scene,"prefix accepted cloned page")
check(short.sonia!(select(:lab,PREFIX_ACTORS[:sonia]))==:registered &&
      $player.pokedex.flags==[true,true,false,false] && short.route1_wooloo_release?,"bad scoped Sonia grant")
prefix_cross(short,:from_lab,:exited_lab)
check(!short.depart!(:to_center,nil) && !short.depart!(:to_route2,nil) &&
      !short.route2_ready? && short.hop_center!(nil)==:wrong_scene,"prefix activated later chapter")
$player,$PokemonGlobal=Marshal.load(Marshal.dump([$player,$PokemonGlobal]))
check(prefix.stage==:exited_lab && prefix.route1_wooloo_release?,"cold prefix read failed")
check(prefix.sonia!(select(:lab,PREFIX_ACTORS[:sonia]))==:already_registered,"repeat prefix granted data again")
puts "MAPID_GALAR_G02_SONIA_PREFIX_OK roles=3 edges=4 dex_grant=1 later_gates=closed mounted_events=0 native=false"

# Door-transfer staging modeled on the real stock source ordering, not a Game.exe proof:
# authorize at the real contact, observe new blank Game_Map in setup, then finish
# only when the very same object has initialized and the avatar has landed.
def scratch_prefix_world
  new_slot
  $scene=Object.new
  $map_factory=Object.new
  $game_temp=Struct.new(:in_battle,:player_transferring,:message_window_showing,:transition_processing).new(false,false,false,false)
  $fixture_maps=PREFIX_ROLES.to_h{|k,s|[k,M.new(s[:id],*s[:size],{},s[:sha256])]}
  PREFIX_EDGES.each do |k,row|
    event(I::TRANSITIONS.fetch(k)[0],row[:contact],"GALAR_G01I_#{k.to_s.upcase}") if row[:contact]
  end
  event(:lab,PREFIX_ACTORS.fetch(:sonia),I::ACTORS.fetch(:sonia)[1])
  mark_starter!
  mark_weald!
  p=prefix
  prefix_cross(p,:from_route1,:arrived_wedgehurst)
  p
end
native=scratch_prefix_world
check(!I.install_native_door_observer!,"unsigned branch installed global hook")
row=PREFIX_EDGES[:to_lab]
go=[7024,14,16,8]
check(!native.authorize_native_door!(:to_lab,select(:town,row[:contact],exact:false)),"forged native Action")
check(native.authorize_native_door!(:to_lab,select(:town,row[:contact])),"legitimate door failed to queue")
check(!native.enter_native_door_frame!([7024,15,16,8],$scene,$map_factory) &&
      !native.enter_native_door_frame!(go,$scene,$map_factory),"wrong/consumed queue remained active")
check(native.authorize_native_door!(:to_lab,select(:town,row[:contact])),"exact queue was not retryable")
frame=native.enter_native_door_frame!(go,$scene,$map_factory)
lab=$fixture_maps.fetch(:lab)
lab.map_id=0
check(frame && native.observe_uninitialized_door_map!(7024,lab,$scene,$map_factory),"real blank target not bound")
lab.map_id=7024
$game_map=lab
check(!native.arrived!(7001) && native.stage==:arrived_wedgehurst,"early on_enter claimed door landing")
$game_player.x,$game_player.y=14,16
check(native.finish_native_door_frame!(frame,$scene,$map_factory) && native.stage==:entered_lab &&
      !native.finish_native_door_frame!(frame,$scene,$map_factory),"native Door phase transition or one-shot was wrong")
check(native.sonia!(select(:lab,PREFIX_ACTORS[:sonia]))==:registered,"authorized new map did not permit Sonia")
door=PREFIX_EDGES[:from_lab]
check(native.authorize_native_door!(:from_lab,select(:lab,door[:contact])),"real Lab exit intent failed")
frame=native.enter_native_door_frame!([7001,45,36,2],$scene,$map_factory)
town=$fixture_maps.fetch(:town)
town.map_id=0
check(native.observe_uninitialized_door_map!(7001,town,$scene,$map_factory),"back door object not bound")
town.map_id=7001
$game_map=town.dup
$game_player.x,$game_player.y=45,36
check(!native.finish_native_door_frame!(frame,$scene,$map_factory) && native.stage==:received_dex,
      "cloned map improperly advanced the chapter")
puts "MAPID_GALAR_G02_NATIVE_DOOR_ORDER_FIXTURE_OK initialized_target=same early_enter_denied=true cloned_target_denied=true native=false"

# Candidate full geometry with no actual installed Center ID or native runtime.
FMAPS=MAPS.merge(
  lab:MAPS[:lab].merge(size:[30,18]),center:MAPS[:center].merge(size:[28,17]),
  magnolia:MAPS[:magnolia].merge(size:[24,18])).freeze
FEDGES=PREFIX_EDGES.merge(
  to_center:edge(c(7243,38,21,38,22,8),[14,15]),from_center:edge(c(7244,14,16,14,15,2),[38,22]),
  to_route2:edge(c(7251,55,5,54,5,6),[8,40]),from_route2:edge(c(7252,8,41,8,40,2),[54,5]),
  to_magnolia:edge(c(7253,42,11,42,12,8),[11,16]),from_magnolia:edge(c(7254,11,17,11,16,2),[42,12])).freeze
FACTORS=PREFIX_ACTORS.merge(hop:c(7282,14,10,14,11,8)).freeze
def full_options
  prefix_options.merge(scope: :through_magnolia_v1,maps:FMAPS,transitions:FEDGES,actors:FACTORS)
end
def full_world
  new_slot
  $scene=Object.new
  $map_factory=Object.new
  $game_temp=Struct.new(:in_battle,:player_transferring,:message_window_showing,:transition_processing).new(false,false,false,false)
  $fixture_maps=FMAPS.to_h{|k,s|[k,M.new(s[:id],*s[:size],{},s[:sha256])]}
  FEDGES.each do |key,row|
    event(I::TRANSITIONS[key][0],row[:contact],"GALAR_G01I_#{key.to_s.upcase}") if row[:contact]
  end
  FACTORS.each do |key,row|
    r,n=I::ACTORS[key]
    event(r,row,n)
  end
  mark_starter!
  mark_weald!
  I.const_get(:Contract).new(**full_options)
end
def real_shaped_transfer(c,key,new_direction,expect)
  row=FEDGES.fetch(key)
  source,dest,_,_,_=I::TRANSITIONS.fetch(key)
  id=FMAPS.fetch(dest)[:id]
  x,y=row[:arrive]
  i=select(source,row[:contact])
  check(c.authorize_native_door!(key,i),"full door was not authorized #{key}")
  check(!c.enter_native_door_frame!([id,x,y,(new_direction==8 ? 2 : 8)],$scene,$map_factory),
        "full door accepted wrong arrival facing")
  check(c.authorize_native_door!(key,i),"rejected facing could not be retried")
  h=c.enter_native_door_frame!([id,x,y,new_direction],$scene,$map_factory)
  m=$fixture_maps.fetch(dest);m.map_id=0
  check(h && c.observe_uninitialized_door_map!(id,m,$scene,$map_factory),"full door did not bind exact blank map #{key}")
  m.map_id=id
  $game_map=m
  $game_player.x,$game_player.y,$game_player.direction=x,y,new_direction
  check(c.finish_native_door_frame!(h,$scene,$map_factory)&&c.stage==expect,"full door wrong arrival #{key}")
end
bad("old Magnolia return is not exact") { I.const_get(:Contract).new(**full_options.merge(
  transitions:FEDGES.merge(from_magnolia:EDGES[:from_magnolia]))) }
c=full_world
prefix_cross(c,:from_route1,:arrived_wedgehurst)
check(!c.authorize_native_door!(:to_center,select(:town,FEDGES[:to_center][:contact])),"Center early bypass")
real_shaped_transfer(c,:to_lab,8,:entered_lab)
check(c.sonia!(select(:lab,FACTORS[:sonia]))==:registered,"source Sonia not registered")
real_shaped_transfer(c,:from_lab,2,:exited_lab)
real_shaped_transfer(c,:to_center,8,:entered_center)
real_shaped_transfer(c,:from_center,2,:entered_center)
check(!c.authorize_native_door!(:to_route2,select(:town,FEDGES[:to_route2][:contact])),"skipped Hop")
real_shaped_transfer(c,:to_center,8,:entered_center)
check(c.hop_center!(select(:center,FACTORS[:hop])) { :declined }==:resolved,"explicit tutorial skip did not count")
real_shaped_transfer(c,:from_center,2,:exited_center)
real_shaped_transfer(c,:to_route2,8,:entered_route2)
real_shaped_transfer(c,:from_route2,4,:entered_route2)
real_shaped_transfer(c,:to_route2,8,:entered_route2)
real_shaped_transfer(c,:to_magnolia,8,:arrived_magnolia)
real_shaped_transfer(c,:from_magnolia,2,:arrived_magnolia)
puts "MAPID_GALAR_G02_COMPLETE_CONTACT_SCOPE_OK exact_maps=6 contact_transfers=8 route2_north_west=true early_skips_blocked=true native=false"
