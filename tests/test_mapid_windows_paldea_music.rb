# frozen_string_literal: true
# Synthetic audio payloads and minimal API doubles; no game files or assets.
require "tmpdir"
require "fileutils"
require "digest"

module RPG
  AudioFile = Struct.new(:name, :volume, :pitch)
end

module MapIDRegional
  def self.owner(id)
    return "Kitakami" if [8063,8064,8065,8075].include?(id)
    return "Paldea" if (8000...9000).cover?(id)
    nil
  end
end

module BlueMapIDHoennReleaseDigests
  def self.sha256(bytes)
    Digest::SHA256.hexdigest(bytes)
  end
end

module BlueMusic
  class << self
    attr_accessor :map_preferences
  end

  def self.valid_track?(name)
    File.file?("Audio/BGM/"+name)
  end

  def self.entry(scope,id)
    map_preferences[id] if scope == "map"
  end

  def self.apply_map(_world)
    :original_result
  end
end

def equal(expected, actual)
  raise "expected #{expected.inspect}, got #{actual.inspect}" unless actual == expected
end

DataMap = Struct.new(:bgm, :autoplay_bgm)
MapFixture = Struct.new(:map_id) do
  def data
    @map ||= DataMap.new(RPG::AudioFile.new("",0,100),false)
  end
end

file = File.expand_path("../scripts/mapid_windows/MapIDPaldeaMusic.rb",__dir__)
source = File.read(file)
tracks = [3,4,7,9,10,11,15,19,21,26,27,28,32,39,40]
profile = [8000,8001,8002,8003,8004,8006,8007,8012,8013,8014,8018,8023,
           8027,8028,8029,8030,8031,8034,8036,8050,8051,8052,8053,8054,8055,8056,
           8063,8064,8065,8066,8069,8073,8074,8075,8076,8078,8080]

Dir.mktmpdir("paldea-score-") do |dir|
  Dir.chdir(dir) do
    FileUtils.mkdir_p("Audio/BGM")
    media = tracks.to_h do |number|
      raw = "OggS" + number.to_s.rjust(2,"0") + "x"*4096
      File.binwrite(format("Audio/BGM/Blue_Paldea_SV_%03d.ogg",number),raw)
      sample = [0,(raw.bytesize-1024)/2,raw.bytesize-1024].map { |i| raw.byteslice(i,1024) }.join
      [number,[raw.bytesize,Digest::SHA256.hexdigest(sample)]]
    end
    equal(1,source.scan("__MAPID_VERIFIED_MEDIA__").length)
    eval(source.sub("__MAPID_VERIFIED_MEDIA__",media.inspect),TOPLEVEL_BINDING,file)

    BlueMusic.map_preferences = {}
    opening = MapIDPaldeaMusic::OPENING_FIELD
    fallback = MapIDPaldeaMusic::FIELD_FALLBACK
    equal(profile,(opening.keys+fallback.keys).sort)
    equal(27,fallback.fetch(8018))
    equal(11,opening.size)
    profile.each do |id|
      world = MapFixture.new(id)
      world.data
      equal(:original_result,BlueMusic.apply_map(world))
      equal(true,world.data.autoplay_bgm)
      equal(format("Blue_Paldea_SV_%03d.ogg",opening[id] || fallback.fetch(id)),world.data.bgm.name)
    end

    west = MapFixture.new(8018)
    west.data.bgm = RPG::AudioFile.new("existing",70,100)
    west.data.autoplay_bgm = true
    BlueMusic.apply_map(west)
    equal("existing",west.data.bgm.name)

    BlueMusic.map_preferences[8018] = ["map","mute"]
    muted = MapFixture.new(8018)
    muted.data
    BlueMusic.apply_map(muted)
    equal(false,muted.data.autoplay_bgm)
    BlueMusic.map_preferences.clear

    outsider = MapFixture.new(6000)
    outsider.data
    BlueMusic.apply_map(outsider)
    equal(false,outsider.data.autoplay_bgm)
    $game_map = west
    previous = RPG::AudioFile.new("preserved_battle",85,100)
    equal(previous,MapIDPaldeaMusic.choose(:wild,previous))
    $game_map = MapFixture.new(8000)
    equal("Blue_Paldea_SV_010.ogg",MapIDPaldeaMusic.choose(:wild,previous).name)

    File.unlink("Audio/BGM/Blue_Paldea_SV_027.ogg")
    missing = MapFixture.new(8018)
    missing.data
    BlueMusic.apply_map(missing)
    equal(false,missing.data.autoplay_bgm)
    equal("",missing.data.bgm.name)
  end
end
puts "PASS: 37 map cues including 8018; native music, mute, battles, foreign maps and missing media"
