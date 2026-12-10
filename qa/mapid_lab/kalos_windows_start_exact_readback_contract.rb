# Headless transport/DB fixture. Not the native Windows engine or a real save.
require "digest"
require "fileutils"
require "json"
raise "not CI fixture" unless File.realpath(Dir.pwd).start_with?(File.realpath(ENV.fetch("RUNNER_TEMP"))+"/")
FakePokemon=Struct.new(:species,:level) do
  def egg? = false
  def fainted? = false
end
FakePlayer=Struct.new(:party,:name) do
  def party_full? = false
end
FakeActor=Struct.new(:transparent) do
  def refresh_charset; end
end
FakeMeta=Struct.new(:blue_regions,:blue_story_mode,:blue_campaign_started,
                    :blue_campaign_mechanics,:blue_campaign_departure,:blue_traditional_starters)
FakeScene=Struct.new(:start_map_id,:start_x,:start_y)
FakeCmd=Struct.new(:code,:parameters)
FakePage=Struct.new(:trigger,:list)
FakeEvent=Struct.new(:id,:name,:x,:y,:pages)
FakeMap=Struct.new(:map_id,:width,:height,:events)

def _INTL(text,*_args) = text
def pbMessage(*_args)
  return $menu.shift if _args.size>1
end
def pbConfirmMessage(*args) = true
def pbRgssExists?(path) = File.file?(path)
def pbCharacterSelect
  $player.name="KalosFixture"
  $identity_choices+=1
end
def pbAddPokemonSilent(id,lvl)
  $player.party << FakePokemon.new(id,lvl)
  true
end
def load_data(path) = $engine.fetch(path)
def need(ok, why)
  raise why unless ok
end
module BlueMapIDHoennReleaseDigests
  def self.self_test! = Digest::SHA256.hexdigest("")=="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
  def self.sha256(raw)
    @file_hashes=(@file_hashes||0)+1
    Digest::SHA256.hexdigest(raw)
  end
  def self.file_hashes = @file_hashes
end
module BlueRegions
  def self.new_state(region) = {"version"=>1,"initial"=>region,"current"=>region,"achievements"=>{}, "leagues"=>[]}
  def self.active? = true
end
module BlueStory
  def self.choose_mode(mode)
    $PokemonGlobal.blue_story_mode=mode
  end
end
module BlueCampaign
  def self.default_mechanics_for(_) = {"actual_fixture"=>true}
end
module BlueRegionStart
  def self.native_decades_start = [9001,2,2,2]
  def self.select_and_prepare = :ordinary
  def self.with_new_game
    select_and_prepare
  end
end
module BlueRegionTravel
  def self.installed? = $travel_is_mounted
  def self.lab_johto_points = false
  def self.lab_hoenn_points = false
  def self.sinnoh_points = false
end
module BlueMapIDRegionalPrologue
  def self.verified_spawn(_unused) = nil
end
module TrainerBattle
  def self.start(*) = false
end
module GameData
  module Species
    def self.try_get(sym) = Struct.new(:name).new(sym.to_s)
  end
  module TrainerType
    def self.try_get(sym) = (sym==:BLUE_KALOS_VIOLA && $compiled_roster)
  end
  module Trainer
    def self.try_get(sym,name,n)
      [sym,name,n]==[:BLUE_KALOS_VIOLA,"Viola",0] && $compiled_roster
    end
  end
end
title, runtime, gate, original = ARGV
%w[KalosOpeningStory KalosOpeningBattle KalosPostViola].each { |name| load File.join(original,name+".rb") }
load title
load runtime
load gate
s=BlueMapIDKalosStartSeal
start=BlueMapIDLabRegionalStart
need(start.enable!, "MapID wrapper did not install")
$PokemonGlobal=FakeMeta.new(BlueRegions.new_state("KANTO"))
$player=FakePlayer.new([FakePokemon.new(:PIKACHU,19)],"Existing")
$game_player=FakeActor.new(false)
$data_system=FakeScene.new(9001,2,2)
$identity_choices=0
$travel_is_mounted=false
old=Marshal.dump([$PokemonGlobal,$player,$data_system])
need(!start.available?("KALOS") && !start.request_initial("KALOS"),"Unsealed start should stay hidden")
$menu=[6,11]
need(BlueKantoTitle.choose_start_region==:cancel,"Unmounted game must never try launch_kalos or select Decades")
need(old==Marshal.dump([$PokemonGlobal,$player,$data_system]),"Blocked title modified existing profile")
$travel_is_mounted=true
$engine={}
FileUtils.mkdir_p("saves")
File.binwrite("saves/fixture.rxdata",old)
s::REQUIRED.each { |path| FileUtils.mkdir_p(File.dirname(path)); File.binwrite(path,"fixture:"+path) }
# In memory only: all production digests stay pinned in the shipped gate source.
# Build a second exact fixture contract as our MapInfos and atlas are fake, never republish these.
fixture_expected=s::EXPECTED.to_h { |path,_| [path,Digest::SHA256.file(path).hexdigest] }.freeze
s.send(:remove_const,:EXPECTED)
s.const_set(:EXPECTED,fixture_expected)
File.write(BlueKalosOpeningBattle::READY_FILE,BlueKalosOpeningBattle::READY_VALUE)
def manifest(s)
  ([s::TAG,"legacy_doors=20","map_count=991",*s::REQUIRED.map { |f| f+"="+Digest::SHA256.file(f).hexdigest }]+[""]).join("\n")
end
def seal_manifest(s)
  data=manifest(s)
  File.binwrite(s::MANIFEST,data)
  Digest::SHA256.hexdigest(data)
end
def actor(id,name,x,y,script)
  FakeEvent.new(id,name,x,y,[FakePage.new(0,[FakeCmd.new(355,[script]),FakeCmd.new(0,[])])])
end
ids=((1..978).to_a+[1074,*(5000..5010),5099,5109]).to_h { |k| [k,true] }
# 977 stock stand-ins plus Elm, eleven opening IDs and two extension IDs.
ids.delete(978)
map={5000=>FakeMap.new(5000,9,6,{}),
     5001=>FakeMap.new(5001,11,7,{101=>actor(101,"KALOS_MOTHER",5,3,"BlueKalosOpening.mother")}),
     5004=>FakeMap.new(5004,27,21,{101=>actor(101,"KALOS_PLAZA_STARTER",10,9,"BlueKalosOpening.aquacorde_plaza")}),
     5010=>FakeMap.new(5010,23,20,{211=>actor(211,"KALOS_VIOLA",11,2,"BlueKalosOpeningBattle.viola")}),
     5008=>FakeMap.new(5008,31,31,{4=>FakeEvent.new(4,"owned gate",15,0,[FakePage.new(1,[
       FakeCmd.new(111,[12,"BlueKalosPostViola.r04_open?"]),FakeCmd.new(201,[0,5109,15,54,8,0])])])})}
map.each { |id,m| $engine["Data/Map#{id}.rxdata"]=m }
$engine["Data/MapInfos.rxdata"]=ids
receipt=seal_manifest(s)
need(!s.bind!(receipt),"Readiness file without compiled roster admitted")
$compiled_roster=Struct.new(:pokemon).new([{species: :SURSKIT,level:10,moves:[:QUICKATTACK,:BUBBLE,:WATERSPORT]},
                                          {species: :VIVILLON,level:12,moves:[:HARDEN,:INFESTATION,:TACKLE]}])
File.binwrite("Data/blue-compile-request.txt","pending")
need(!s.bind!(receipt),"Pending compiler were admitted")
File.unlink("Data/blue-compile-request.txt")
need(!s.bind!("0"*64),"Unpinned receipt was admitted")
File.binwrite(BlueKalosPostViola::READY_FILE,"not admitted in R04 stage")
need(!s.bind!(receipt),"R05 readiness was admitted")
File.unlink(BlueKalosPostViola::READY_FILE)
map[5004].events[101].pages[0].list[0].parameters=["not an Aquacorde actor"]
need(!s.bind!(receipt),"Wrong starter actor was admitted")
map[5004].events[101].pages[0].list[0].parameters=["BlueKalosOpening.aquacorde_plaza"]
need(s.bind!(receipt) && start.available?("KALOS"),"Positive fixture did not reach gate")
bind_hash_calls=BlueMapIDHoennReleaseDigests.file_hashes
80.times { need(start.available?("KALOS"),"Cached exact runtime recheck diverged") }
need(BlueMapIDHoennReleaseDigests.file_hashes==bind_hash_calls,"Native menu still invokes full Ruby file SHA")
backup=File.binread("Data/trainers.dat")
mutated=backup.dup
mutated.setbyte(0,mutated.getbyte(0)^1)
File.binwrite("Data/trainers.dat",mutated)
need(!start.available?("KALOS") && !start.request_initial("KALOS"),"Changed trainer data left choice active")
File.binwrite("Data/trainers.dat",backup)
$menu=[6]
need(BlueKantoTitle.choose_start_region==:integrated,"Kalos did not use existing New Game")
need(start.consume_initial.nil? && old==Marshal.dump([$PokemonGlobal,$player,$data_system]),
     "Continue or idle title consumed Kalos or rewrote prior profile")
# Fresh engine profile, before the replacement New Game segment only.
$PokemonGlobal=FakeMeta.new
$player=FakePlayer.new([],"")
need(BlueRegionStart.with_new_game==true && [$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==[5000,2,1] &&
     $player.party.empty? && $identity_choices==1 && $player.name=="KalosFixture" &&
     start.prologue_pending?("KALOS") && $PokemonGlobal.blue_regions["achievements"]=={},
     "Fresh Kalos did not start in bedroom with identity, empty party and no achievements")
$game_map=map[5000]
local=BlueKalosOpening.flags
$menu=[0]
need(!BlueKalosOpening.choose_starter(local) && $player.party.empty?,
     "Starter could be collected from the title/bedroom")
$game_map=map[5004]
$menu=[0]
need(BlueKalosOpening.aquacorde_plaza && local["letter_received"]==true &&
     $player.party.map { |mon| [mon.species,mon.level] }==[[:CHESPIN,5]] &&
     start.prologue_in_progress?("KALOS") && !start.prologue_pending?("KALOS"),
     "Aquacorde failed to grant and register exact lone new partner")
need(!BlueKalosOpening.route2_open?,"Partner skipped the mother's letter")
$game_map=map[5001]
need(BlueKalosOpening.mother && BlueKalosOpening.route2_open? && !start.prologue_in_progress?("KALOS"),
     "Authentic letter interaction did not complete opening")
need(File.binread("saves/fixture.rxdata")==old && $PokemonGlobal.blue_regions["achievements"]=={} &&
     !BlueKalosPostViola.r04_open?, "Previous save or BUG badge modified")
puts "MAPID_WINDOWS_KALOS_NEW_GAME_SEAL_CONTRACT_OK "+JSON.generate(
  {spawn:s::SPAWN,first_partner_map:5004,letter_map:5001,initial_party:0,continue_write:false,
   badge_granted:false,negative_controls:8,fixture_engine:true,compiled:false,native:false,installed:false})
puts "MAPID_KALOS_START_EXACT_BYTES_RECHECK_OK title_queries=80 extra_hashes=0 one_byte_same_size_rejected=true"
