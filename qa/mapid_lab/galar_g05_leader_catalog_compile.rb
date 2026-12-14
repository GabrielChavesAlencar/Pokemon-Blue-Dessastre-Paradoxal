# Compile the Stow and late-gym leader parties against exact Essentials and stock files.
# Use stock level-up moves; no claim of original move parity.
require "digest"
require "json"
require "fileutils"
require_relative "../../scripts/regions/GalarStowArenaCast"
require_relative "../../scripts/regions/GalarLateGymStory"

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
types,trainers,species=tables.values_at("trainer_types.dat","trainers.dat","species.dat")
ck([types,trainers,species].all?{|q|q.is_a?(Hash)&&!q.empty?},"invalid stock tables")
type_rows={}
added={}
rules={}
details={}
late = BlueGalarLateGymStory::TRACK.map do |gym,track|
  type,name,version=track.first(3)
  rows = BlueGalarLateGymStory::TEAMS.fetch(gym).map{|sp,lv,form| [sp,form,lv]}
  [gym,type,name,version,rows]
end
stow=BlueGalarStowArenaCast::PARTY.map do |edition,rows|
  (gym,type,name)=edition==:sword ? [:bea,:BLUE_GALAR_BEA,"Bea"] : [:allister,:BLUE_GALAR_ALLISTER,"Allister"]
  ck(rows.last.first==BlueGalarStowArenaCast::ACE.fetch(edition),"edition ace mismatch")
  [gym,type,name,0,rows]
end
ck(late.size==4&&stow.size==2,"incomplete leader batch")
names_path=File.join(__dir__,"galar_gym_pbs/","trainers_galar_late_gyms.txt")
declared={}
key=nil
File.foreach(names_path,encoding:"UTF-8") do |raw|
  raw=raw.strip
  next if raw.empty?||raw.start_with?("#")
  if m=/\A\[([A-Z0-9_]+),([^,\]]+)\]\z/.match(raw)
    key=[m[1].to_sym,m[2]]
    ck(!declared.key?(key),"duplicate declared late gym")
    declared[key]=[]
  elsif m=/\APokemon\s*=\s*([A-Z0-9_]+),(\d+)\z/.match(raw)
    ck(key,"unscoped PBS Pokemon")
    declared.fetch(key)<<[m[1].to_sym,0,Integer(m[2])]
  elsif m=/\AForm\s*=\s*(\d+)\z/.match(raw)
    ck(key&&!declared.fetch(key).empty?&&declared.fetch(key).last[1]==0,"unscoped PBS form")
    declared.fetch(key).last[1]=Integer(m[1])
  else
    raise "unexpected late gym PBS line"
  end
end
ck(declared==late.to_h{|_,type,name,_,rows|[[type,name],rows]},"story and late gym PBS disagree")
(late+stow).each do |gym,type,name,version,rows|
  id=[type,name,version]
  ck(version==0&&!types.key?(type)&&!type_rows.key?(type)&&!trainers.key?(id)&&!added.key?(id),
     "stock or candidate trainer collision: #{name}")
  mons=rows.map do |sp,form,level|
    code=form.zero? ? sp : :"#{sp}_#{form}"
    s=species[code]
    ck(s&&s.instance_variable_get(:@form)==form&&level.between?(1,100),"invalid exact species/form/level: #{name} #{code}")
    {species:sp,form:form,level:level}
  end
  ck(mons.size==4,"invalid gym team size")
  type_rows[type]=GameData::TrainerType.new(id:type,real_name:"Líder de Ginásio",
    gender:[:melony,:bea].include?(gym) ? 1 : 0,base_money:160,skill_level:10,pbs_file_suffix:"galar_leaders")
  added[id]=GameData::Trainer.new(id:id,trainer_type:type,real_name:name,version:version,items:[],
    real_lose_text:"Você venceu a batalha.",pokemon:mons,pbs_file_suffix:"galar_leaders")
  rules[gym]=(gym==:piers ? "noDynamax all" : (gym==:raihan ? "2v2" : "standard"))
  details[gym]={"key"=>id,"pokemon"=>mons}
end
FileUtils.mkdir(out)
proof={}
[["trainers.dat",trainers,added],["trainer_types.dat",types,type_rows]].each do |file,orig,new_rows|
  candidate=Marshal.dump(orig.merge(new_rows))
  loaded=Marshal.load(candidate)
  ck(loaded.size==orig.size+new_rows.size,"compiled catalog size changed unexpectedly")
  [orig,new_rows].each{|rows|ck(rows.all?{|k,v|Marshal.dump(v)==Marshal.dump(loaded.fetch(k))},"compiled catalog changed an exact entry")}
  File.binwrite(File.join(out,file),candidate)
  proof[file]={"sha256"=>Digest::SHA256.hexdigest(candidate),"new_rows"=>new_rows.size,"old_rows"=>orig.size}
end
File.write(File.join(out,"receipt.json"),JSON.generate({"schema"=>"mapid-galar-stow-late-leaders-scratch-v1",
  "catalogs"=>proof,"leaders"=>details,"required_rules_not_mounted"=>rules,
  "stock_unchanged"=>true,"mounted"=>false,"native"=>false,"installer"=>false})+"\n")
puts "MAPID_GALAR_G05_LEADER_CATALOG_BATCH_OK types=6 trainers=6 stock_changed=0 native=false"
