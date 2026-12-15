# frozen_string_literal: true
require 'minitest/autorun'
require 'digest'
require 'tmpdir'
require 'fileutils'

module RPG
  AudioFile = Struct.new(:name,:volume,:pitch)
end

NPCTrainer = Struct.new(:trainer_type,:name)

module BluePocoPaldeaNative
  IDS=[8000,8001,8002,8003,8012,8013,8014,8027,8028,8029,8031].freeze
  class << self
    attr_accessor :disabled
    def active?(id)
      id!=disabled && IDS.include?(id)
    end
  end
end

module BlueMusic
  class << self
    attr_accessor :choices
    def apply_map(_map); :native_value; end
    def entry(section,key); choices[[section,key]]; end
    def valid_track?(name); File.file?("Audio/BGM/#{name}"); end
  end
end

private

def pbGetWildBattleBGM(*args,**kw); $PokemonGlobal&.nextBattleBGM || fixture_base(:wild,args,kw); end
def pbGetTrainerBattleBGM(*args,**kw); $PokemonGlobal&.nextBattleBGM || fixture_base(:trainer,args,kw); end
def pbGetTrainerBattleBGMFromType(*args,**kw); $PokemonGlobal&.nextBattleBGM || fixture_base(:type,args,kw); end
def pbGetWildVictoryBGM(*args,**kw); $PokemonGlobal&.nextBattleVictoryBGM || fixture_base(:wild_win,args,kw); end
def pbGetTrainerVictoryBGM(*args,**kw); $PokemonGlobal&.nextBattleVictoryBGM || fixture_base(:trainer_win,args,kw); end
def fixture_base(label,args,kw)
  $base_calls.push([label,args,kw])
  $base_cue || RPG::AudioFile.new("foreign_#{label}",66,100)
end

require_relative 'PaldeaAudio'
require_relative 'make_audio_receipt'
class PaldeaAudioFixture < Minitest::Test
  RawMap=Struct.new(:bgm,:autoplay_bgm)
  class FixtureMap
    attr_reader :map_id,:raw
    def initialize(id)
      @map_id=id
      @raw=@map=RawMap.new(RPG::AudioFile.new("donor",67,100),false)
    end
  end
  A=BluePocoPaldeaAudio
  module Crypto
    def self.sha256(bytes); Digest::SHA256.hexdigest(bytes); end
  end
  TRACKS=[3,4,7,9,10,11,15,19,21,26,27,28,32,39,40].freeze

  def setup
    @pwd=Dir.pwd
    @tmp=Dir.mktmpdir
    Dir.chdir(@tmp)
    FileUtils.mkdir_p("Audio/BGM")
    @tracks=TRACKS.to_h do |n|
      bytes="OggSfixture#{n}"
      File.binwrite("Audio/BGM/#{A.asset(n)}",bytes)
      [n,Crypto.sha256(bytes)]
    end
    A.instance_variable_set(:@ready,false)
    BluePocoPaldeaNative.disabled=nil
    BlueMusic.choices={}
    $game_map=nil
    $PokemonGlobal=Struct.new(:nextBattleBGM,:nextBattleVictoryBGM).new
    $base_cue=nil
    $base_calls=[]
  end
  def teardown
    Dir.chdir(@pwd)
    FileUtils.remove_entry(@tmp)
  end
  def field(id)
    map=FixtureMap.new(id)
    assert_equal :native_value,BlueMusic.apply_map(map)
    map.raw
  end
  def cue(value,n,victory=false)
    assert_equal [(victory ? "../../Audio/BGM/" : "")+format("Blue_Paldea_SV_%03d.ogg",n),80,100],value.to_a
  end
  def use_map(id); $game_map=FixtureMap.new(id); end
  def test_all_11_field_and_exact_ownership
    assert A.install!(Crypto,@tracks)
    {8000=>4,8001=>26,8002=>28,8003=>26,8012=>27,8013=>27,8014=>27,
     8027=>3,8028=>9,8029=>15,8031=>32}.each do |id,n|
      raw=field(id)
      assert_equal true,raw.autoplay_bgm
      cue(raw.bgm,n)
    end
    [372,4004,5005,6010,7011,8004,8030,8083,9022].each do |id|
      assert_equal "donor",field(id).bgm.name
      use_map(id)
      assert_equal "foreign_wild",pbGetWildBattleBGM.name
      assert_equal "foreign_trainer",pbGetTrainerBattleBGM.name
    end
    BluePocoPaldeaNative.disabled=8000
    assert_equal "donor",field(8000).bgm.name
    use_map(8000)
    assert_equal "foreign_trainer",pbGetTrainerBattleBGM.name
  end
  def test_battle_defaults_victory_paths_and_forwarding
    assert A.install!(Crypto,@tracks)
    use_map(8028)
    cue(pbGetWildBattleBGM(:test,position: 1),10)
    assert_equal [:wild,[:test],{position: 1}],$base_calls.last
    cue(pbGetWildVictoryBGM,11,true)
    [8012,8013,8014].each do |id|
      use_map(id)
      cue(pbGetWildBattleBGM,21)
      cue(pbGetWildVictoryBGM,11,true)
    end
    [8000,8001,8002,8003,8027,8029,8031].each do |id|
      use_map(id)
      cue(pbGetWildBattleBGM,10)
      cue(pbGetWildVictoryBGM,11,true)
    end
    cue(pbGetTrainerBattleBGM,39)
    cue(pbGetTrainerBattleBGMFromType(:GENERIC),39)
    cue(pbGetTrainerVictoryBGM,40,true)
  end
  def test_rival_requires_signed_map_exact_trainer_type_name_and_single_opponent
    assert A.install!(Crypto,@tracks)
    nemona=NPCTrainer.new(:PALDEAN_SV_NEMONA,"Nemona")
    arven=NPCTrainer.new(:PALDEA_QA_ARVEN,"Arven")
    use_map(8000)
    cue(pbGetTrainerBattleBGM([nemona]),7)
    cue(pbGetTrainerBattleBGMFromType(:PALDEAN_SV_NEMONA),39)
    cue(pbGetTrainerBattleBGM([nemona,arven]),39)
    cue(pbGetTrainerBattleBGM(NPCTrainer.new(:PALDEAN_SV_NEMONA,"Impostor")),39)
    cue(pbGetTrainerBattleBGM(NPCTrainer.new(:GENERIC,"Nemona")),39)
    use_map(8012)
    cue(pbGetTrainerBattleBGM(nemona),7)
    use_map(8028)
    cue(pbGetTrainerBattleBGM(arven),19)
    cue(pbGetTrainerBattleBGM(nemona),39)
    cue(pbGetTrainerVictoryBGM(arven),40,true)
    use_map(8029)
    cue(pbGetTrainerBattleBGM(arven),39)
    use_map(4000)
    assert_equal "foreign_trainer",pbGetTrainerBattleBGM(nemona).name
  end
  def test_deliberate_scripted_local_and_map_cues_stay_native
    assert A.install!(Crypto,@tracks)
    use_map(8028)
    BlueMusic.choices[["map",8028]]=["map","mute"]
    assert_equal "donor",field(8028).bgm.name
    $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new("deliberate_story",45,90)
    $PokemonGlobal.nextBattleVictoryBGM=RPG::AudioFile.new("deliberate_win",55,90)
    # Explicit pending custom cue, even a non-local-looking name, is not a generic global default.
    assert_same $PokemonGlobal.nextBattleBGM,pbGetWildBattleBGM
    assert_same $PokemonGlobal.nextBattleBGM,pbGetTrainerBattleBGM
    assert_same $PokemonGlobal.nextBattleVictoryBGM,pbGetWildVictoryBGM
    assert_same $PokemonGlobal.nextBattleVictoryBGM,pbGetTrainerVictoryBGM
    $PokemonGlobal.nextBattleBGM=$PokemonGlobal.nextBattleVictoryBGM=nil
    $base_cue=RPG::AudioFile.new("Blue_Paldea_SV_007",40,100)
    assert_same $base_cue,pbGetTrainerBattleBGM
    $base_cue=RPG::AudioFile.new("",0,100)
    assert_same $base_cue,pbGetTrainerBattleBGM
    $base_cue=nil
    BlueMusic.choices[["global","wild"]]=["wild","mute"]
    assert_equal "foreign_wild",pbGetWildBattleBGM.name
  end
  def test_fails_closed_for_no_port_or_wrong_missing_or_symlink_media
    BluePocoPaldeaNative.disabled=8000
    refute A.install!(Crypto,@tracks)
    BluePocoPaldeaNative.disabled=nil
    refute A.install!(Crypto,@tracks.merge(3=>"0"*64))
    path="Audio/BGM/#{A.asset(3)}"
    File.rename(path,path+".original")
    refute A.install!(Crypto,@tracks)
    File.symlink(File.basename(path)+".original",path)
    refute A.install!(Crypto,@tracks)
    use_map(8028)
    assert_equal "foreign_wild",pbGetWildBattleBGM.name
    assert_equal "donor",field(8028).bgm.name
  end
end

class PaldeaAudioFastFixture < Minitest::Test
  A=BluePocoPaldeaAudio
  B=PaldeaAudioReceiptBuilder
  class CountCrypto
    attr_reader :sizes
    def initialize; @sizes=[]; end
    def sha256(bytes); @sizes<<bytes.bytesize; Digest::SHA256.hexdigest(bytes); end
  end
  def setup
    @pwd=Dir.pwd
    @tmp=Dir.mktmpdir
    Dir.chdir(@tmp)
    FileUtils.mkdir_p("Audio/BGM")
    FileUtils.mkdir_p(File.dirname(A::RECEIPT_PATH))
    @crypto=CountCrypto.new
    @pins=A::TRACKS.to_h do |track|
      bytes="OggS".b + ([track].pack("C")*65536)
      File.binwrite(path(track),bytes)
      [track,Digest::SHA256.hexdigest(bytes)]
    end
    A.instance_variable_set(:@ready,false)
    A.instance_variable_set(:@admitted_audio_stamps,nil)
    BluePocoPaldeaNative.disabled=nil
    BlueMusic.choices={}
    $game_map=nil
    $PokemonGlobal=Struct.new(:nextBattleBGM,:nextBattleVictoryBGM).new
    $base_cue=nil
    $base_calls=[]
  end
  def teardown
    Dir.chdir(@pwd)
    FileUtils.remove_entry(@tmp)
  end
  def path(track); "Audio/BGM/"+A.asset(track); end
  def seal(text); Digest::SHA256.hexdigest(text); end
  def receipt
    observation=A.capture_audio_observation(@crypto)
    File.binwrite("before.tsv",observation)
    whole=A::TRACKS.map{|n| format("%03d\t%s\n",n,@pins.fetch(n))}.join
    File.binwrite("expected.sha",whole)
    installed=A::TRACKS.map{|n| format("%03d\t%s\n",n,Digest::SHA256.file(path(n)).hexdigest)}.join
    File.binwrite("actual.sha",installed)
    File.binwrite("after.tsv",A.capture_audio_observation(@crypto))
    B.compose("before.tsv","after.tsv","expected.sha","actual.sha")
  end
  def publish(raw)
    File.binwrite(A::RECEIPT_PATH,raw)
    seal(raw)
  end
  def test_verified_fast_path_checks_all_11_and_never_full_hashes_at_boot
    pin=publish(receipt)
    @crypto.sizes.clear
    assert A.install!(@crypto,@pins,receipt_sha256: pin)
    assert_equal 16,@crypto.sizes.size
    assert_operator @crypto.sizes.max,:<=,A::RECEIPT_LIMIT
    assert_operator @crypto.sizes.sum,:<,55_000
    A::FIELD.each do |id,track|
      map=PaldeaAudioFixture::FixtureMap.new(id)
      assert_equal :native_value,BlueMusic.apply_map(map)
      assert_equal A.asset(track),map.raw.bgm.name
      assert map.raw.autoplay_bgm
    end
    $game_map=PaldeaAudioFixture::FixtureMap.new(372)
    assert_equal "foreign_wild",pbGetWildBattleBGM.name
  end
  def test_missing_forged_misrooted_and_false_whole_hash_proofs_fail_closed
    raw=receipt
    refute A.install!(@crypto,@pins,receipt_sha256: seal(raw))
    pin=publish(raw)
    File.binwrite(A::RECEIPT_PATH,raw.sub(A::RECEIPT_MAGIC,"FORGED"))
    refute A.install!(@crypto,@pins,receipt_sha256: pin)
    refute A.install!(@crypto,@pins,receipt_sha256: publish(raw.sub(File.realpath("."),"/wrong/root")))
    refute A.install!(@crypto,@pins,receipt_sha256: publish(raw.sub(@pins.fetch(3),"2"*64)))
    refute A.install!(@crypto,@pins,receipt_sha256: publish(raw.lines[0..-2].join))
    File.binwrite("actual.sha",File.binread("actual.sha").sub(@pins.fetch(3),"1"*64))
    assert_raises(ArgumentError){B.compose("before.tsv","after.tsv","expected.sha","actual.sha")}
    File.binwrite("actual.sha",File.binread("expected.sha"))
    File.binwrite("after.tsv",File.binread("after.tsv").sub("003","339"))
    assert_raises(ArgumentError){B.compose("before.tsv","after.tsv","expected.sha","actual.sha")}
  end
  def test_same_size_unsampled_edit_with_restored_mtime_and_file_replacement_refuse_prior_receipt
    pin=publish(receipt)
    before=File.stat(path(3))
    sleep 0.02
    File.open(path(3),"r+b"){|io|io.seek(16384);io.write("X")}
    File.utime(before.atime,before.mtime,path(3))
    after=File.stat(path(3))
    assert_equal before.size,after.size
    assert_equal before.mtime,after.mtime
    refute_equal before.ctime,after.ctime
    refute A.install!(@crypto,@pins,receipt_sha256: pin)
    File.rename(path(4),path(4)+".old")
    File.symlink(File.basename(path(4)+".old"),path(4))
    refute A.install!(@crypto,@pins,receipt_sha256: pin)
  end
  def test_unavailable_receipt_uses_whole_file_fallback_only_when_not_requested
    @crypto.sizes.clear
    assert A.install!(@crypto,@pins)
    assert_equal [65540]*15,@crypto.sizes
  end
  def test_track_revalidation_catches_changes_while_hooks_installed
    pin=publish(receipt)
    assert A.install!(@crypto,@pins,receipt_sha256: pin)
    assert_equal A.asset(3),A.audio(3).name
    File.open(path(3),"ab"){|io|io.write("X")}
    assert_nil A.audio(3)
    assert_equal A.asset(4),A.audio(4).name
  end
end
