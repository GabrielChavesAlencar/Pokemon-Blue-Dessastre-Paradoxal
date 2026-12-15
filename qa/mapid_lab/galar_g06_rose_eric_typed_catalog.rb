# Scope: Original Eric three-stage roster; no physical hunt contacts mounted.
require "digest"
require "json"
require_relative "../../scripts/regions/GalarRoseLine"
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
wb=File.binread(File.join(world,"receipt.json"),262145)
need(wb.bytesize.between?(1,262144),"invalid input receipt")
w=JSON.parse(wb)
need(w.values_at("maps","rose_reception","cup_story_parties","late_gym_parties","midgame_parties")==[47,7037,14,4,4]&&
   w.values_at("native","installer","launch_permitted","active_bindings","monorail_open")==[false,false,false,false,false],
   "requires complete sealed typed 47-map base")
species=Marshal.load(pin(File.join(stock,"Data/species.dat"),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",true))
base=%w[trainer_types.dat trainers.dat].to_h do |n|
  [n,Marshal.load(pin(File.join(world,"Data",n),w.fetch("files").fetch("Data/"+n)))]
end
type=:BLUE_GALAR_MACRO_COSMOS_ERIC
parties={};proof={}
teams=BlueGalarRoseLine::ERIC
need(teams.length==3 && teams.map(&:length)==[2,2,2],"Eric must have exactly three sequential original parties")
teams.each_with_index do |team,i|
  version=i+1;key=[type,"Eric",version]
  mons=team.map do |name,regional,level|
    form=case regional
    when :base;0
    when :galarian
      need(name==:MEOWTH&&version==1,"only original first Eric party has Galarian Meowth")
      2
    else
      raise ArgumentError,"unhandled original form"
    end
    candidate=species[form.zero? ? name : ("%s_%d"%[name,form]).to_sym]
    need(level==47&&candidate&&candidate.instance_variable_get(:@form)==form,"original species or Galarian Meowth form not available in stock")
    [name,level,form]
  end
  parties[key]=GameData::Trainer.new(id:key,trainer_type:type,real_name:"Eric",version:version,items:[],
    pokemon:mons.map{|sp,lv,f|{species:sp,level:lv,form:f}},real_lose_text:"Você me achou!",pbs_file_suffix:"galar_rose_line")
  proof[version]={trainer:key,party:mons,physical_spot:nil,battle_enabled:false}
end
Dir.mkdir(out)
typed={"trainer_types.dat"=>{type=>GameData::TrainerType.new(id:type,real_name:"Macro Cosmos",gender:0,
  base_money:100,pbs_file_suffix:"galar_rose_line")},"trainers.dat"=>parties}
catalog=typed.to_h do |n,rows|
  before=base.fetch(n)
  need((before.keys&rows.keys).empty?,"overlapping prior trainer catalog")
  blob=Marshal.dump(before.merge(rows));back=Marshal.load(blob)
  need(back.size==before.size+rows.size&&(before.merge(rows)).all?{|k,v|Marshal.dump(v)==Marshal.dump(back.fetch(k))},
    "existing trainer or source party changed")
  File.binwrite(File.join(out,n),blob)
  [n,{before:w.fetch("files").fetch("Data/"+n),after:sha(blob),added:rows.size}]
end
File.write(File.join(out,"receipt.json"),JSON.generate({prior:sha(wb),catalog:catalog,eric:proof,
   active_battles:0,native:false,installer:false,launch_permitted:false})+"\n")
puts "MAPID_GALAR_G06_ERIC_THREE_AUTHENTIC_TYPED_PARTIES_OK teams=3 meowth_galar=true active_battles=0 native=false"
