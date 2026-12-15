# Compile original Route 8 typed rosters into a detached 57-map catalog, without contacts.
require "digest"
require "json"
require_relative "../../scripts/regions/GalarRoute8Trainers"
module GameData
  module ClassMethodsSymbols;end
  module InstanceMethods
    def get_property_for_PBS(_);nil;end
  end
  module Stat
    def self.each_main;end
  end
  class Species;end
  class Move;end
end
def need(v,m);raise ArgumentError,m unless v;end
def sha(x);Digest::SHA256.hexdigest(x);end
def pin(path,digest,git=false)
  need(File.file?(path)&&!File.symlink?(path)&&File.size(path).between?(1,16_000_000),"missing typed input")
  v=File.binread(path)
  actual=git ? Digest::SHA1.hexdigest("blob #{v.bytesize}\0"+v) : sha(v)
  need(actual==digest,"wrong exact data bytes: "+path)
  v
end
world,stock,engine,out=ARGV
scratch=File.realpath(ENV.fetch("RUNNER_TEMP"))
need(ENV["GITHUB_ACTIONS"]=="true"&&[world,out].all?{|p|File.realpath(File.dirname(p))==scratch&&!File.symlink?(p)}&&
     !File.exist?(out),"detached hosted assembly only")
{"014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |name,h|
  bytes=pin(File.join(engine,"Data/Scripts/010_Data/002_PBS data",name),h,true)
  eval(bytes,TOPLEVEL_BINDING,name,1)
end
m=BlueGalarRoute8Trainers
wb=File.binread(File.join(world,"receipt.json"),262145)
need(wb.bytesize.between?(1,262144),"invalid input receipt")
w=JSON.parse(wb)
need(w.values_at("maps","route8_signed_grass_cells","route9_party_count","held_visual_reciprocals")==[57,110,2,3]&&
  w.values_at("native","installer","launch_permitted","active_bindings","route8_encounters_mounted")==[false,false,false,false,false],
  "requires the sealed complete 57-map base")
need(w["actual_transfers"]==0,"cannot add source over live transfers")
files=w.fetch("files")
changed=%w[Data/trainer_types.dat Data/trainers.dat]
need(files.keys.count{|n|n.match?(%r{\AData/Map\d+\.rxdata\z})}==57,"incomplete physical map set")
files.each{|n,h|need(!n.start_with?("/")&&n.split("/").none?{|v|["",".",".."].include?(v)},"unsafe relative path");pin(File.join(world,n),h)}
stock_species=Marshal.load(pin(File.join(stock,"Data/species.dat"),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",true))
parties=m::PARTIES.values.to_h do |key,team|
  p=team.map do |sp,lv,gender|
    row=stock_species[sp]
    need(row && row.instance_variable_get(:@form)==0 && (36..37).cover?(lv) && [0,1].include?(gender),"missing exact original base species or invalid profile")
    {species:sp,level:lv,form:0,gender:gender}
  end
  [key,GameData::Trainer.new(id:key,trainer_type:key[0],real_name:key[1],version:key[2],
    items:[],pokemon:p,real_lose_text:"Boa batalha!",pbs_file_suffix:"galar_route08_original")]
end
types=m::TYPES.to_h do |id,(name,gender,money)|
  [id,GameData::TrainerType.new(id:id,real_name:name,gender:gender,base_money:money,pbs_file_suffix:"galar_route08_original")]
end
plan=m::CONTACTS.to_h do |k,(zone,size,roles,_)|
  p=m.plan(map:7018,zone:zone,contact:k)
  yield_original=roles.sum{|role|key,team=m::PARTIES.fetch(role);m::TYPES.fetch(key[0]).last*team.map{|q|q[1]}.max}
  need(!p[:can_start]&&p[:reward_original]==yield_original&&p[:opponents].length==size[0].to_i&&
    !m.plan(map:7019,zone:zone,contact:k)&&!m.plan(map:7018,zone:zone==:scrub ? :frost : :scrub,contact:k),
    "detached contact escaped physical scope or original reward does not match the roster")
  [k,{zone:zone,mode:size,opponents:p[:opponents],reward_original:p[:reward_original],actor:nil,x:nil,y:nil,active:false}]
end
double=plan.fetch(:colleagues)
need(double[:mode]=="2v2"&&double[:opponents].map{|k|k[1]}==%w[Jordan Alison]&&
     [1,2,2,2,2,2]==parties.values.map{|t|t.pokemon.size}.sort&&plan.size==5&&
     !m.plan(map:7018,zone: :scrub,contact: :jordan)&&!m.plan(map:7018,zone: :scrub,contact: :alison),
     "original two-trainer battle split or roster cardinality changed")
core=pin(File.join(engine,"Data/Scripts/012_Overworld/002_Battle triggering/001_Overworld_BattleStarting.rb"),
  "185c26b0869749671dbb28d1653a539e2256d90c",true)
need(core.include?('setBattleRule("#{foe_trainers.length}v#{foe_trainers.length}")')&&
  core.include?("def self.generate_foes(*args)")&&core.include?("when Array   # [trainer type, trainer name, version number, speech (optional)]"),
  "native engine must accept two distinct trainer records in a single double battle")
Dir.mkdir(out);Dir.mkdir(File.join(out,"Data"))
proof={"trainer_types.dat"=>types,"trainers.dat"=>parties}.to_h do |n,added|
  label="Data/"+n;h=files.fetch(label)
  old=Marshal.load(pin(File.join(world,label),h))
  need((old.keys&added.keys).empty?&&added.size==6,"existing trainer key collision")
  bytes=Marshal.dump(old.merge(added));read=Marshal.load(bytes)
  need(read.size==old.size+6&&old.merge(added).all?{|k,v|Marshal.dump(v)==Marshal.dump(read.fetch(k))},
       "retained or new trainer records changed")
  File.binwrite(File.join(out,label),bytes)
  [label,{before:h,after:sha(bytes),added:6}]
end
File.write(File.join(out,"receipt.json"),JSON.generate({
 predecessor:sha(wb),base_route8_sha256:files.fetch("Data/Map7018.rxdata"),rosters:m::PARTIES,
 contacts:plan,catalog:proof,world_maps_verified:57,physical_placements:0,active_battles:0,
 accounts_for_original_rewards:true,all_previous_trainers_retained:true,source_overlay_only:true,
 native:false,installer:false,launch_permitted:false
})+"\n")
puts "MAPID_GALAR_G05_ROUTE8_SIX_ORIGINAL_TRAINERS_ON_57_MAP_SOURCE_OK typed=6 contacts=5 doubles=1 maps_unchanged=57 placements=0 active=0 native=false"
