# Compile the Route 6 story parties against exact Essentials and stock files.
# Use stock level-up moves; no claim of original move parity.
require "digest"
require "json"
require "fileutils"
require_relative "../../scripts/regions/GalarRoute6Story"

module GameData
  module ClassMethodsSymbols; end
  module InstanceMethods
    def get_property_for_PBS(_);nil;end
  end
  module Stat
    def self.each_main;end
  end
  class Species;end
end
def ck(x,m);raise m unless x;end
def bytes(path,pin)
  ck(File.file?(path)&&!File.symlink?(path)&&File.size(path).between?(1,18_000_000),"missing compiled data")
  raw=File.binread(path)
  ck(Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw)==pin,"unreviewed revision: "+File.basename(path))
  raw
end
stock,ess,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
ck(ENV["GITHUB_ACTIONS"]=="true"&&File.realpath(File.dirname(out))==tmp&&!File.exist?(out)&&!File.symlink?(out),
   "scratch catalog only")
base=File.join(ess,"Data/Scripts/010_Data/002_PBS data")
{"014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |f,pin|
  path=File.join(base,f)
  eval(bytes(path,pin),TOPLEVEL_BINDING,path)
end
bins={"trainer_types.dat"=>"f21d3c70fb87eb589048d04bb3acb0510166b28d",
      "trainers.dat"=>"591a6285f842f627c43791a0cecede66d9f2b970",
      "species.dat"=>"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d"}
tables=bins.to_h{|f,pin|[f,Marshal.load(bytes(File.join(stock,"Data",f),pin))]}
type=:BLUE_GALAR_ROUTE6_YELL
types=tables.fetch("trainer_types.dat")
trainers=tables.fetch("trainers.dat")
species=tables.fetch("species.dat")
ck([types,trainers,species].all?{|q|q.is_a?(Hash)&&!q.empty?},"invalid stock tables")
ck(!types.key?(type),"Route 6 trainer type already reserved")
type_entry=GameData::TrainerType.new(id:type,real_name:"Recruta da Team Yell",gender:2,
    base_money:80,skill_level:10,pbs_file_suffix:"galar_route6_story")
added={}
keys={}
BlueGalarRoute6Story::TEAMS.each do |tag,rows|
  version=tag==:yell_one ? 0 : 1
  name="Recruta Rota 6"
  id=[type,name,version]
  ck(!trainers.key?(id)&&!added.key?(id),"trainer catalog collision")
  mons=rows.map do |sp,form,level,gender|
    f=form.zero? ? sp : :"#{sp}_#{form}"
    candidate=species[f]
    ck(candidate&&candidate.instance_variable_get(:@form)==form,
       "missing exact Route 6 species/form #{f}")
    {species:sp,form:form,level:level,gender:gender}
  end
  added[id]=GameData::Trainer.new(id:id,trainer_type:type,real_name:name,version:version,items:[],
      real_lose_text:"Vamos deixar você passar.",pokemon:mons,pbs_file_suffix:"galar_route6_story")
  keys[tag]=id
end
FileUtils.mkdir(out)
proof={}
[["trainers.dat",trainers,added],["trainer_types.dat",types,{type=>type_entry}]].each do |file,orig,new_rows|
  candidate=Marshal.dump(orig.merge(new_rows))
  loaded=Marshal.load(candidate)
  ck(orig.all?{|key,val|Marshal.dump(val)==Marshal.dump(loaded.fetch(key))},"changed an unrelated trainer")
  ck(new_rows.all?{|key,val|Marshal.dump(val)==Marshal.dump(loaded.fetch(key))},"wrong compiled trainer round-trip")
  File.binwrite(File.join(out,file),candidate)
  proof[file]={"sha256"=>Digest::SHA256.hexdigest(candidate),"new_rows"=>new_rows.size,"old_rows"=>orig.size}
end
File.write(File.join(out,"receipt.json"),JSON.generate({"schema"=>"mapid-galar-g04-route6-trainers-scratch-v1",
  "catalogs"=>proof,"keys"=>keys,"stock_unchanged"=>true,"mounted"=>false,"native"=>false,"installer"=>false})+"\n")
puts "MAPID_GALAR_G04_ROUTE6_TRAINER_CATALOG_OK types=1 trainers=2 stock_changed=0 native=false"
