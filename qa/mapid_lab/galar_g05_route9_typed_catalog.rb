# Scope: Authentic Route 9 Yell and Marnie native-format records.
require "digest"
require "json"
require_relative "../../scripts/regions/GalarRoute9WaterStory"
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
wraw=File.binread(File.join(world,"receipt.json"),262145)
need(wraw.bytesize.between?(1,262144),"invalid receipt size")
w=JSON.parse(wraw)
need(w.values_at("maps","cup_story_parties","late_gym_parties","midgame_parties","eric_parties")==[53,14,4,4,3]&&
     w.values_at("route9_tunnel_bay_outer_remain_unbound","native","installer","launch_permitted","active_bindings","monorail_open")==[true,false,false,false,false,false],
     "wrong 53-map source")
dir=File.join(__dir__,"galar_route09_pbs")
ids=BlueGalarRoute9WaterStory
rosters=pin(File.join(dir,"trainers_galar_route09.txt"),"cf67e33c3e1ea374428a7b0fcb2061e8ff46957d",true)
types=pin(File.join(dir,"trainer_types_galar_route09.txt"),"a7b5cab021470db7ef9c77472f259e67ebe2df27",true).force_encoding(Encoding::UTF_8)
need(types.valid_encoding?,"invalid Route 9 PBS encoding")
pokes={}
current=nil
rosters.each_line do |l|
  l=l.strip
  next if l.empty?||l.start_with?("#")
  if (m=l.match(/\A\[([A-Z_0-9]+),([A-Za-z]+)\]\z/))
    current=[m[1].to_sym,m[2],0]
    need(!pokes.key?(current),"duplicate Route 9 PBS trainer")
    pokes[current]=[]
  elsif (m=l.match(/\APokemon = ([A-Z_0-9]+),([0-9]+)\z/))
    pokes.fetch(current).push([m[1].to_sym,m[2].to_i,0])
  elsif (m=l.match(/\AForm = ([0-9]+)\z/))
    q=pokes.fetch(current).last
    need(q&&q[2]==0,"unattached or repeated form override")
    q[2]=m[1].to_i
  else
    raise ArgumentError,"unexpected Route 9 party property"
  end
end
need(pokes=={ids::YELL=>ids::YELL_TEAM,ids::MARNIE=>ids::MARNIE_TEAM},"PBS and original battle ledger differ")
rules={
 ids::YELL[0]=>["Recruta da Team Yell",0,80],ids::MARNIE[0]=>["Treinadora Pokémon",1,80]
}
species=Marshal.load(pin(File.join(stock,"Data/species.dat"),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",true))
all=pokes.to_h do |key,party|
  final=party.map do |sp,lvl,f|
    native=species[f.zero? ? sp : ("%s_%d"%[sp,f]).to_sym]
    need(native&&native.instance_variable_get(:@form)==f,"missing exact Route 9 species form")
    {species:sp,level:lvl,form:f}
  end
  [key,GameData::Trainer.new(id:key,trainer_type:key[0],real_name:key[1],version:key[2],items:[],pokemon:final,
     real_lose_text:"Boa batalha!",pbs_file_suffix:"galar_route09_story")]
end
typed=rules.to_h do |k,(n,g,m)|
  part=types.split("[#{k}]").last.split("[",2).first
  need(part.include?("Name = #{n}")&&part.include?("Gender = "+(g==0 ? "Male" : "Female"))&&part.include?("BaseMoney = #{m}"),
       "PBS trainer type changed")
  [k,GameData::TrainerType.new(id:k,real_name:n,gender:g,base_money:m,pbs_file_suffix:"galar_route09_story")]
end
Dir.mkdir(out)
files={"trainers.dat"=>all,"trainer_types.dat"=>typed}.to_h do |n,rows|
  h=w["files"].fetch("Data/"+n)
  old=Marshal.load(pin(File.join(world,"Data",n),h))
  need(rows.size==2&&(old.keys&rows.keys).empty?,"route 9 would replace a previous trainer")
  new_=Marshal.dump(old.merge(rows));back=Marshal.load(new_)
  need(back.size==old.size+2&&old.merge(rows).all?{|k,v|Marshal.dump(v)==Marshal.dump(back.fetch(k))},
       "existing parties or states changed")
  File.binwrite(File.join(out,n),new_)
  [n,{before:h,after:sha(new_),added:rows.size}]
end
File.write(File.join(out,"receipt.json"),JSON.generate({predecessor:sha(wraw),catalog:files,
    teams:{yell:pokes.fetch(ids::YELL),marnie:pokes.fetch(ids::MARNIE)},assigned_map:nil,active_battles:0,
    native:false,installer:false,launch_permitted:false})+"\n")
puts "MAPID_GALAR_G05_ROUTE9_TWO_ORIGINAL_TRAINERS_TYPED_OK battles=2 galar_linoone=true installed_battles=0 native=false"
