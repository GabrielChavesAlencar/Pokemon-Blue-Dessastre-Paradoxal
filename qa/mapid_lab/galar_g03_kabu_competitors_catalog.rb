# Typed companion trainer content for the three fixed Kabu encounters.
# This compiler emits only detached catalog files; no battle starts or saves.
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
require_relative "../../scripts/regions/GalarKabuMissionHost"
doc=JSON.parse(File.binread(File.join(__dir__,"galar_kabu_competitor_rosters.json")))
receipt=File.binread(File.join(world,"receipt.json"),65537)
check(receipt.bytesize.between?(1,65536),"invalid prior receipt")
baseline=JSON.parse(receipt)
check(doc.values_at("schema","native")==["galar-kabu-competitive-partners-v1",false]&&
  baseline.values_at("native","mounted","installer")==[false,false,false],"unexpected source")
rows=doc.fetch("rows")
contacts=BlueGalarKabuMissionHost::BATTLE
check(rows.keys.sort==contacts.keys.map(&:to_s).sort,"actor set drift")
species=Marshal.load(signed(File.join(stock,"Data/species.dat"),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",true))
types={};parties={};binding_refs={}
rows.each do |actor,row|
  name,wild,party=row.values_at("name","wild","party")
  expected_name,expected_len,gender={"vulpix"=>["Darren",2,0],"litwick"=>["Chaka",2,1],"sizzlipede"=>["Elle",1,1]}.fetch(actor)
  sp,lv=contacts.fetch(actor.to_sym).first(2)
  check(name==expected_name&&wild==[sp.to_s,lv]&&species.key?(sp)&&party.size==expected_len,"wrong trial host contact")
  items=party.map do |s,l,g|
    check(s.is_a?(String)&&s.match?(/\A[A-Z0-9_]+\z/)&&species.key?(s.to_sym)&&l==24&&
      {"male"=>0,"female"=>1}[g]==gender,"Kabu team missing exact species, gender or level")
    {species:s.to_sym,level:l,gender:gender}
  end
  id=:"BLUE_GALAR_KABU_COMPETITOR_#{actor.upcase}"
  types[id]=GameData::TrainerType.new(id:id,real_name:"Desafiante do ginásio",gender:gender,
    base_money:80,pbs_file_suffix:"galar_kabu_competitors")
  key=[id,name,0]
  parties[key]=GameData::Trainer.new(id:key,trainer_type:id,real_name:name,version:0,
    real_lose_text:"Fim do desafio.",items:[],pokemon:items,pbs_file_suffix:"galar_kabu_competitors")
  binding_refs[actor]={trainer:key,wild:wild,event:contacts[actor.to_sym][2]}
end
Dir.mkdir(out)
files={"trainer_types.dat"=>types,"trainers.dat"=>parties}.to_h do |f,entries|
  pre=baseline.fetch("files").fetch("Data/"+f)
  stock_map=Marshal.load(signed(File.join(world,"Data",f),pre))
  check((stock_map.keys&entries.keys).empty?,"would shadow stock trainer")
  bytes=Marshal.dump(stock_map.merge(entries));readback=Marshal.load(bytes)
  check(readback.size==stock_map.size+3&&stock_map.all?{|k,v|Marshal.dump(v)==Marshal.dump(readback.fetch(k))},
    "stock changed")
  File.binwrite(File.join(out,f),bytes)
  [f,{before:pre,after:hex(bytes),inserted:entries.size}]
end
File.binwrite(File.join(out,"receipt.json"),JSON.generate({scope:"galar-kabu-mission",source:hex(receipt),
  files:files,bindings:binding_refs,armed:false,native:false,installer:false,mounted:false})+"\n")
puts "MAPID_GALAR_G03_KABU_COMPETITORS_TYPED_OK partners=3 monsters=5 attacks_unmodified=true native=false"
