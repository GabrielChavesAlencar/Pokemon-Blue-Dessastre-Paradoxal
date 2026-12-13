# Build only the Map7011 Land delta against the signed preimage. Never patch the game.
require "digest"
require "json"
require "fileutils"

DEC_INDEX_BLOB="6901f5fa54bcb3ee7d4fe98d40b2912185501b30"
DEC_TABLE_BLOB="6f6a4ec311a4ef416ea8b97ff6c9d36cb391b2f4"
STOCK_CLASS_BLOB="e69d300dd0e21690e5970452017e4c2bd457021a"
STOCK_CHANCE_BLOB="79cbafb8bd3e5e827cd09b6ca070a13bb70d94aa"
FOLLOWERS={
  "SKWOVET"=>"1f7205c752d729604267b4d00f42afc2064086b6",
  "ROOKIDEE"=>"d2726a94ff2872b7087e7c00f139df6d20ced863",
  "WOOLOO"=>"a84305320f8b42240387b7cb2b1a2a10d86ea58f",
  "NICKIT"=>"028b9d09b4ad613e233526a2011bd99e865ac77b"
}.freeze

def need(ok,why); raise why unless ok; end
def verify(path,git)
  need(File.file?(path)&&!File.symlink?(path),"regular pinned input required")
  raw=File.binread(path)
  need(Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw)==git,"wrong pinned input: #{File.basename(path)}")
  raw
end
def sha(raw); Digest::SHA256.hexdigest(raw); end

module GameData
  module ClassMethodsSymbols; end
  module InstanceMethods; end
end
module RPG
  class MapInfo; end
end

repo=File.expand_path(File.join(__dir__,"../.."))
base,stock,assembled,out=ARGV.map{|p|File.expand_path(p)}
runner_tmp=File.expand_path(ENV.fetch("RUNNER_TEMP"))
need(ENV["GITHUB_ACTIONS"]=="true"&&out.start_with?(runner_tmp+File::SEPARATOR)&&!File.exist?(out)&&
     !out.start_with?(repo+File::SEPARATOR),"require unused hosted scratch destination")
raw=verify(File.join(base,"Data/encounters.dat"),DEC_TABLE_BLOB)
index=Marshal.load(verify(File.join(base,"Data/MapInfos.rxdata"),DEC_INDEX_BLOB))
need(index.is_a?(Hash)&&!index.key?(7011),"baseline already contains Map7011")
source=verify(File.join(stock,"Data/Scripts/010_Data/002_PBS data/013_Encounter.rb"),STOCK_CLASS_BLOB)
require File.join(stock,"Data/Scripts/010_Data/002_PBS data/013_Encounter.rb")
types=verify(File.join(stock,"Data/Scripts/010_Data/001_Hardcoded data/013_EncounterType.rb"),STOCK_CHANCE_BLOB)
land_blocks=types.scan(/GameData::EncounterType\.register\(\{([^}]+)\}\)/m).
  flatten.select{|p|p.match?(/:id\s*=>\s*:Land\b/)}
need(land_blocks.length==1,"could not prove stock Land trigger chance")
land=Integer(land_blocks[0].match(/:trigger_chance\s*=>\s*(\d+)/)[1],10)
need(land==21,"wrong stock snapshot default")
intro=JSON.parse(File.read(assembled))
need(intro["native"]==false&&intro["installer"]==false&&intro["events"]==[7261,7262,7263,7264,7265]&&
  intro["route_1_grass"].size==42&&intro["grass_component_sizes"]==[8,10,11,13],"unknown Route 1 stage")
path=File.join(repo,"qa/mapid_lab/galar_route01_pbs/encounters_galar_route01_hidden.txt")
lines=File.readlines(path,chomp:true).map(&:strip).reject{|l|l.empty?||l.start_with?("#")}
need(lines.shift=="[7011,0]"&&lines.shift=="Land"&&lines.size==5,"nonlocal or explicit rate written to PBS")
table=lines.map do |row|
  f=row.match(/\A(\d+),([A-Z]+),(\d+),(\d+)\z/)
  need(f,"malformed encounter row")
  [f[1].to_i,f[2].to_sym,f[3].to_i,f[4].to_i]
end
require File.join(repo,"scripts/regions/GalarRoute1EncounterSource")
need(table==BlueGalarRoute1EncounterSource::HIDDEN.map{|s,w,l,h|[w,s,l,h]}&&
  sha(File.binread(path))==intro["land_pbs_sha256"],"encounter payload unapproved")
table0=Marshal.load(raw)
need(table0.is_a?(Hash)&&!table0.empty?&&table0.keys.all?{|k|k.is_a?(Symbol)}&&
  table0.values.all?{|v|v.is_a?(GameData::Encounter)&&v.map!=7011}&&
  table0.keys.none?{|k|k.to_s.start_with?("7011_")},"baseline table conflict or malformed")
sealed=table0.transform_values{|row|sha(Marshal.dump(row))}
row=GameData::Encounter.new(id: :"7011_0",map:7011,version:0,step_chances:{Land:land},
  types:{Land:table},pbs_file_suffix:"galar_route01_hidden")
new_raw=Marshal.dump(table0.merge(:"7011_0"=>row))
merged=Marshal.load(new_raw)
inserted=merged.delete(:"7011_0")
need(merged.keys==table0.keys&&sealed==merged.transform_values{|v|sha(Marshal.dump(v))},
  "another region's encounter row changed")
need(inserted.id==:"7011_0"&&inserted.map==7011&&inserted.version==0&&inserted.step_chances=={Land:land}&&
  inserted.types=={Land:table},"changed Galar table on round trip")
asset_manifest=FOLLOWERS.to_h do |species,h|
  relative="Graphics/Characters/Followers/#{species}.png"
  bytes=verify(File.join(base,relative),h)
  [species,{"path"=>relative,"sha256"=>sha(bytes),"git_blob"=>h}]
end
FileUtils.mkdir_p(out)
File.binwrite(File.join(out,"encounters.dat"),new_raw)
File.write(File.join(out,"receipt.json"),JSON.generate({
  map:7011,old:sha(raw),candidate:sha(new_raw),source_map:sha(File.binread(assembled)),
  existing_rows:merged.size,added_rows:1,stock_land:land,changed_original_rows:0,
  follows_reuse:asset_manifest,native:false,installer:false
})+"\n")
puts "MAPID_GALAR_G01B_ROUTE1_CATALOG_DELTA_OK added=1 changed_other=0 stock_land=21 reused_sheets=4 native=false installer=false"
