# Compile the five Route 5 story trainer records into a detached 24-map candidate.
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
require_relative "../../scripts/regions/GalarRoute5Story"
g=BlueGalarRoute5Story
receipt=File.binread(File.join(world,"receipt.json"),65537)
check(receipt.bytesize.between?(1,65536),"invalid world receipt")
baseline=JSON.parse(receipt)
check(baseline.values_at("candidate_maps","rekeyed_hulbury","native","mounted","installer")==[24,true,false,false,false],
  "trainer compiler requires the exact sealed 24-map candidate")
species=Marshal.load(signed(File.join(stock,"Data/species.dat"),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",true))
yell=:BLUE_GALAR_ROUTE5_YELL;hop=:BLUE_GALAR_ROUTE5_HOP
types={yell=>"Recruta da Team Yell",hop=>"Treinador Pokémon"}.to_h do |type,name|
  [type,GameData::TrainerType.new(id:type,real_name:name,gender:0,base_money:80,skill_level:10,
    pbs_file_suffix:"galar_route05_story")]
end
keys={
  [yell,"Grunt A",0]=>g::FIRST,[yell,"Grunt B",0]=>g::SECOND
}
[:GROOKEY,:SCORBUNNY,:SOBBLE].each_with_index do |st,i|
  keys[[hop,"Hop",i]]=g::HOP+[[g::STARTERS.fetch(st),0,21,0]]
end
parties=keys.to_h do |key,roster|
  items=roster.map do |id,form,level,gender|
    check(species.key?(id)&&(!form.nonzero?||species.values.any?{|x|x.instance_variable_get(:@species)==id&&
      x.instance_variable_get(:@form)==form})&&gender==0&&level.between?(17,21),"missing signed starter or regional form")
    {species:id,level:level,gender:gender}.merge(form.zero? ? {} : {form:form})
  end
  type,n,version=key
  [key,GameData::Trainer.new(id:key,trainer_type:type,real_name:n,version:version,
    real_lose_text:"Boa batalha!",items:[],pokemon:items,pbs_file_suffix:"galar_route05_story")]
end
Dir.mkdir(out)
files={"trainer_types.dat"=>types,"trainers.dat"=>parties}.to_h do |f,entries|
  pre=baseline.fetch("files").fetch("Data/"+f)
  original=Marshal.load(signed(File.join(world,"Data",f),pre))
  check((original.keys&entries.keys).empty?,"would shadow a trainer: "+f)
  merged=Marshal.dump(original.merge(entries))
  readback=Marshal.load(merged)
  check(readback.size==original.size+entries.size&&
    original.all?{|k,v|Marshal.dump(v)==Marshal.dump(readback.fetch(k))},"stock changed")
  File.binwrite(File.join(out,f),merged)
  [f,{before:pre,after:hex(merged),inserted:entries.size}]
end
File.binwrite(File.join(out,"receipt.json"),JSON.generate({source:hex(receipt),files:files,armed:false,
  native:false,installer:false,mounted:false})+"\n")
puts "MAPID_GALAR_G03_ROUTE5_TRAINERS_TYPED_OK rivals=1 starter_versions=3 yell=2 stock_unchanged=true native=false"
