# First-three gym trainer and reusable reward data. Source-only, never opens the game.
require "digest"
require "json"
module GameData
  module ClassMethodsSymbols;end
  module InstanceMethods
    def get_property_for_PBS(_);nil;end
  end
  module Stat
    def self.each_main;end
  end
  class Species;end
end
def check(v,tag);raise ArgumentError,tag unless v;end
def hex(raw);Digest::SHA256.hexdigest(raw);end
def signed(path,pin,git=false)
  check(File.file?(path)&&!File.symlink?(path)&&File.size(path).between?(1,16_000_000),"missing input: "+path)
  bytes=File.binread(path)
  actual=git ? Digest::SHA1.hexdigest("blob #{bytes.bytesize}\0"+bytes) : hex(bytes)
  check(pin==actual,"hash mismatch: "+path)
  bytes
end
world,stock,engine,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
check(ENV["GITHUB_ACTIONS"]=="true"&&[world,out].all?{|p|File.realpath(File.dirname(p))==tmp&&!File.symlink?(p)}&&
  !File.exist?(out),"fresh CI candidate only")
{"014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |name,id|
  f=File.join(engine,"Data/Scripts/010_Data/002_PBS data",name)
  eval(signed(f,id,true),TOPLEVEL_BINDING,name,1)
end
require_relative "../../scripts/regions/GalarFirstThreeGyms"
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
def check(v,tag);raise ArgumentError,tag unless v;end
def hex(raw);Digest::SHA256.hexdigest(raw);end
def signed(path,pin,git=false)
  check(File.file?(path)&&!File.symlink?(path)&&File.size(path).between?(1,16_000_000),"missing input: "+path)
  bytes=File.binread(path)
  actual=git ? Digest::SHA1.hexdigest("blob #{bytes.bytesize}\0"+bytes) : hex(bytes)
  check(pin==actual,"hash mismatch: "+path)
  bytes
end
world,stock,engine,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
check(ENV["GITHUB_ACTIONS"]=="true"&&[world,out].all?{|p|File.realpath(File.dirname(p))==tmp&&!File.symlink?(p)}&&
  !File.exist?(out),"fresh CI candidate only")
{"006_Item.rb"=>"94ac69921fb4a3c22c730d5155d3a559a3d6afb5",
 "014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |name,id|
  f=File.join(engine,"Data/Scripts/010_Data/002_PBS data",name)
  eval(signed(f,id,true),TOPLEVEL_BINDING,name,1)
end
source=File.binread(File.join(world,"receipt.json"),65537)
check(source.bytesize.between?(1,65536),"invalid sealed world receipt")
w=JSON.parse(source)
check(w.values_at("candidate_maps","rekeyed_hulbury","typed_route5_installed_in_candidate","native","mounted","installer")==
 [24,true,true,false,false,false],"wrong scoped world")
species=Marshal.load(signed(File.join(stock,"Data/species.dat"),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",true))
moves=Marshal.load(signed(File.join(stock,"Data/moves.dat"),"698261511dcc72b5403c39da2e9bea0d57d58ebc",true))
g=BlueGalarFirstThreeGyms
types={}
rows={}
expected_moves={milo: :MAGICALLEAF,nessa: :WHIRLPOOL,kabu: :WILLOWISP}
reward_names={milo:"MT10 de Galar",nessa:"MT36 de Galar",kabu:"MT38 de Galar"}
old={}
%w[trainer_types.dat trainers.dat items.dat].each do |f|
  old[f]=Marshal.load(signed(File.join(world,"Data",f),w.fetch("files").fetch("Data/"+f)))
end
ref=old.fetch("items.dat").fetch(:TM79)
check(ref.pocket>0,"unverified TM pocket")
items={}
g::ORDER.each do |role|
  id,n,v=g::TRAINERS.fetch(role)
  contact=g::TEAMS.fetch(role).map do |sp,lv,form|
    check(species.key?(sp)&&lv.between?(19,27)&&form==0,"unexpected leader team")
    {species:sp,level:lv}
  end
  types[id]=GameData::TrainerType.new(id:id,real_name:"Líder de Ginásio",gender:role==:nessa ? 1 : 0,
    base_money:160,pbs_file_suffix:"galar_first_three")
  key=[id,n,v]
  rows[key]=GameData::Trainer.new(id:key,trainer_type:id,real_name:n,version:v,items:[],pokemon:contact,
    real_lose_text:"Boa batalha!",pbs_file_suffix:"galar_first_three")
  item=g::REWARDS.fetch(role)
  mv=expected_moves.fetch(role)
  check(moves.key?(mv)&&!old["items.dat"].key?(item),"missing move or existing scoped machine")
  items[item]=GameData::Item.new(id:item,real_name:reward_names.fetch(role),real_name_plural:reward_names.fetch(role),
    pocket:ref.pocket,price:0,field_use:3,move:mv,consumable:false,
    real_description:"MT reutilizável recebida no Ginásio de Galar.",pbs_file_suffix:"galar_first_three_rewards")
end
Dir.mkdir(out)
f={"trainer_types.dat"=>types,"trainers.dat"=>rows,"items.dat"=>items}.to_h do |name,added|
  base=old.fetch(name)
  check(added.size==3&&(base.keys&added.keys).empty?,"would replace original data")
  raw=Marshal.dump(base.merge(added)); readback=Marshal.load(raw)
  check(readback.size==base.size+3&&base.all?{|k,v|Marshal.dump(v)==Marshal.dump(readback.fetch(k))},
    "original Galar/stock entries changed")
  if name=="items.dat"
    check(g::ORDER.all?{|role|
      v=readback[g::REWARDS.fetch(role)]
      [v.field_use,v.move,v.consumable]==[3,expected_moves.fetch(role),false]
      },"gym reward is not the scoped reusable TM")
  end
  File.binwrite(File.join(out,name),raw)
  [name,{before:w["files"]["Data/"+name],after:hex(raw),added:added.keys}]
end
File.binwrite(File.join(out,"receipt.json"),JSON.generate({world:hex(source),files:f,teams:3,tm_rewards:3,
  dynamax:false,native:false,mounted:false,installer:false})+"\n")
puts "MAPID_GALAR_G03_FIRST_THREE_GYMS_TYPED_OK leaders=3 machines=3 originals_unchanged=true native=false"
