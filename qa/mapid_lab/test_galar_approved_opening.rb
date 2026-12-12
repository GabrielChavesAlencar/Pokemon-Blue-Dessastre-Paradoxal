# Portable Ruby fixture for G01B. Does not load Essentials/Game.exe or touch a real save.
require "open3"
require "rbconfig"
require "tmpdir"
require_relative "../../scripts/regions/GalarApprovedOpening"

O = BlueGalarApprovedOpening
IV = O::STATE_IVAR
Actor = Struct.new(:name,:map_id,:x,:y,:trigger)
MapFixture = Struct.new(:map_id,:width,:height,:events)
Position = Struct.new(:x,:y,:direction)
Interpreter = Struct.new(:event,:active) do
  def running?; active; end
  def get_self; event; end
end
SystemFixture = Struct.new(:map_interpreter)
MoveFixture = Struct.new(:id)
Owner = Struct.new(:id)
class TrainerFixture
  attr_accessor :id,:party
  def initialize(id)
    @id,@party = id,[]
  end
  def party_full?; party.length >= 6; end
end
class Pokemon
  attr_reader :personalID,:species,:level,:moves,:owner
  def initialize(species,level,trainer,*_)
    @species,@level,@owner = species,level,Owner.new(trainer.id)
    $serial += 1
    @personalID,@moves = $serial,[]
  end
  def forget_all_moves; moves.clear; end
  def learn_move(move); moves << MoveFixture.new(move); end
end
module GameData
  module Species
    def self.get(id); Struct.new(:name).new(id.to_s); end
  end
  module Move
    def self.get(id); MoveFixture.new(id); end
  end
end
module EventHandlers
  @handlers = {}
  def self.add(phase,key,callback)
    raise "duplicate callback" if @handlers.key?([phase,key])
    @handlers[[phase,key]] = callback
  end
  def self.trigger(phase,*args)
    @handlers.each { |(p,_),callback| callback.call(*args) if p == phase }
  end
end

def _INTL(text,*_args); text; end
def pbMessage(*_args); $choice; end
def pbConfirmMessage(*_args); $confirm; end
def pbAddToPartySilent(partner)
  $attempts += 1
  return false if $refuse || $player.party_full?
  if $fake_success
    return true
  end
  $player.party << partner
  true
end

def must(condition,label)
  raise "fixture failure: #{label}" unless condition
end

# These are provisional placements from the pinned visual outlines, not a
# production claim about native tile passability, actor placement or rights.
MEET = {map: 7001,id: 1201,xy: [14,41],approach: [14,42],direction: 8}.freeze
YARD = {map: 7000,id: 1202,xy: [42,15],approach: [42,16],direction: 8}.freeze

def mount_map(mid,land=[0,0],direction=2)
  w,h = O::MAP_SIZES.fetch(mid,[36,26])
  $game_map = MapFixture.new(mid,w,h,{})
  $game_player = Position.new(*land,direction)
end

def fixture_contact(role)
  binding = {meeting: MEET,yard: YARD}.fetch(role)
  mount_map(binding[:map],binding[:approach],binding[:direction])
  actor = Actor.new(O::ACTOR_NAMES.fetch(role),binding[:map],*binding[:xy],0)
  $game_map.events[binding[:id]] = actor
  interpreter = Interpreter.new(actor,true)
  $game_system = SystemFixture.new(interpreter)
  interpreter
end

def fixture_cross(phase,bad_departure: false,bad_landing: false,without_leave: false)
  src,dst,_ = O::CROSSINGS.fetch(phase)
  mid,x,y,direction = src
  mount_map(mid,[x,y+(bad_departure ? 1 : 0)],direction)
  nw,nh = O::MAP_SIZES.fetch(dst[0])
  next_map = MapFixture.new(dst[0],nw,nh,{})
  EventHandlers.trigger(:on_leave_map,dst[0],next_map) unless without_leave
  $game_map = next_map
  $game_player = Position.new(dst[1]+(bad_landing ? 1 : 0),dst[2],direction)
  EventHandlers.trigger(:on_enter_map,mid)
end

def reset
  $serial,$attempts,$choice,$confirm,$refuse,$fake_success = 100,0,0,true,false,false
  $player,$PokemonGlobal = TrainerFixture.new(960),Object.new
  mount_map(7021)
  must(O.start_prologue! && O.phase == :opening,"fresh story receipt")
end

def cold_fixture(path,kind)
  payload = Marshal.load(File.binread(path))
  $serial,$attempts,$choice,$confirm,$refuse,$fake_success = 400,0,0,true,false,false
  $player,$PokemonGlobal = payload.fetch(:player),payload.fetch(:global_metadata)
  if kind == "before"
    must(O.phase == :met_leon && O.starter_receipt.nil? && $player.party.empty?,"cold Leon progress")
    fixture_cross(:met_leon)
    fixture_cross(:inbound)
    must(O.offer_starter!(fixture_contact(:yard)) == :granted,"cold pre-choice resumes true offer")
    must(O.starter_in_current_party? && $attempts == 1,"one actual fixture partner from resumed offer")
  else
    r = O.starter_receipt
    must(r && r[:personal_id] == $player.party.first.personalID && O.starter_in_current_party?,
         "cold stored receipt identifies the individual")
    must(O.offer_starter!(fixture_contact(:yard)) == :already_granted && $attempts.zero?,
         "cold post-choice cannot duplicate")
  end
  print "COLD_#{kind.upcase}_OK"
end

O.attach!(meeting: MEET,yard: YARD)
if ARGV[0] == "--cold"
  cold_fixture(ARGV.fetch(1),ARGV.fetch(2))
  exit
end

tests = 0
def case_check(name)
  yield
  puts "PASS #{name}"
end

Dir.mktmpdir("galar-b01b-marshal-fixture-") do |dir|
  before_file = File.join(dir,"before.fixture")
  after_file = File.join(dir,"after.fixture")
  case_check("no premature offering, meeting or arrival progress") do
    reset
    must(O.offer_starter!(fixture_contact(:yard)) == :not_ready,"yard before meeting")
    must(!O.meet_leon!(fixture_contact(:meeting)),"station without first walk")
    fixture_cross(:opening,without_leave: true)
    must(O.phase == :opening,"arrival alone")
    fixture_cross(:opening,bad_departure: true)
    must(O.phase == :opening,"warp from even same two map IDs")
    fixture_cross(:opening,bad_landing: true)
    must(O.phase == :opening && $attempts.zero?,"wrong arrival")
  end
  tests += 1
  case_check("first dry corridor is starter-independent") do
    fixture_cross(:opening)
    fixture_cross(:outbound)
    must(O.phase == :at_station && $player.party.empty?,"first arrival before starter")
    fixture_cross(:met_leon)
    must(O.phase == :at_station,"cannot return through story first")
  end
  tests += 1
  case_check("station contact only through the bound Action event") do
    i = fixture_contact(:meeting)
    must(!O.meet_leon!(Interpreter.new(i.event,true)),"wrong interpreter")
    i.event.trigger = 1
    must(!O.meet_leon!(i),"non-Action trigger")
    i.event.trigger = 0
    $game_player.direction = 2
    must(!O.meet_leon!(i),"wrong facing")
    $game_player.direction = 8
    must(O.meet_leon!(i) && O.phase == :met_leon && !O.meet_leon!(i),"station story only once")
    File.binwrite(before_file,Marshal.dump(player: $player,global_metadata: $PokemonGlobal))
  end
  tests += 1
  case_check("portable cold process restores Leon then grants once") do
    out,err,st = Open3.capture3(RbConfig.ruby,__FILE__,"--cold",before_file,"before")
    must(st.success? && out == "COLD_BEFORE_OK","cold before: #{out} #{err}")
  end
  tests += 1
  case_check("return through both rails then decline and retry safely") do
    fixture_cross(:met_leon)
    must(O.offer_starter!(fixture_contact(:yard)) == :not_ready,"mere teleport to yard after one crossing")
    fixture_cross(:inbound)
    i = fixture_contact(:yard)
    $choice = 3
    must(O.offer_starter!(i) == :declined,"cancel option")
    $choice = 0
    $confirm = false
    must(O.offer_starter!(i) == :declined && $attempts.zero?,"negative confirmation")
    $confirm = true
    $refuse = true
    must(O.offer_starter!(i) == :not_added && O.starter_receipt.nil?,"helper refusal")
    $refuse = false
  end
  tests += 1
  case_check("storage helper fake success is not a receipt") do
    $fake_success = true
    begin
      O.offer_starter!(fixture_contact(:yard))
      raise "expected helper mutation check"
    rescue RuntimeError => e
      raise unless e.message == "unexpected native party mutation"
    end
    $fake_success = false
    must(O.phase == :at_yard && O.starter_receipt.nil? && $player.party.empty?,"no synthesized receipt")
  end
  tests += 1
  case_check("all three actual grant shapes and cold resume") do
    [:GROOKEY,:SCORBUNNY,:SOBBLE].each_with_index do |s,i|
      reset
      fixture_cross(:opening)
      fixture_cross(:outbound)
      must(O.meet_leon!(fixture_contact(:meeting)),"meet among variants")
      fixture_cross(:met_leon)
      fixture_cross(:inbound)
      $choice = i
      a = fixture_contact(:yard)
      existing = Pokemon.new(:YAMPER,5,$player)
      $player.party << existing
      must(O.offer_starter!(a) == :granted && O.starter_in_current_party?,"valid #{s}")
      mon = $player.party.last
      must(mon.species == s && mon.moves.map(&:id) == O::MOVES.fetch(s) &&
        $player.party.first.equal?(existing) && $player.party.length == 2,"append, preserve first and moves")
      must(O.offer_starter!(a) == :already_granted && $attempts == 1,"repeat contact")
      $player.party.shift
      File.binwrite(after_file,Marshal.dump(player: $player,global_metadata: $PokemonGlobal))
      out,err,st = Open3.capture3(RbConfig.ruby,__FILE__,"--cold",after_file,"after")
      must(st.success? && out == "COLD_AFTER_OK","cold after #{s}: #{out} #{err}")
      $player.party.clear
      must(O.offer_starter!(a) == :already_granted,"release cannot reset the receipt")
    end
  end
  tests += 1
  case_check("full party, unrelated save context and corrupted metadata") do
    reset
    fixture_cross(:opening)
    fixture_cross(:outbound)
    must(O.meet_leon!(fixture_contact(:meeting)),"meet for full party")
    fixture_cross(:met_leon)
    fixture_cross(:inbound)
    i = fixture_contact(:yard)
    $player.party = (1..6).map { Pokemon.new(:YAMPER,4,$player) }
    must(O.offer_starter!(i) == :party_full && $attempts.zero?,"does not send to box or replace")
    $player.id += 1
    must(O.offer_starter!(i) == :not_ready && O.starter_receipt.nil?,"different player")
    $PokemonGlobal.instance_variable_set(IV,{0 => "invalid"})
    must(O.phase.nil?,"invalid metadata not a usable state")
    mount_map(7021)
    $player.party.clear
    must(!O.start_prologue!,"malformed state is not overwritten")
  end
  tests += 1
end
puts "MAPID_GALAR_G01B_STARTER_STORAGE_CONTRACT_OK scenarios=#{tests} variants=3 cold_fixture_reads=4 native=false mounted=false saves_personal=0"
