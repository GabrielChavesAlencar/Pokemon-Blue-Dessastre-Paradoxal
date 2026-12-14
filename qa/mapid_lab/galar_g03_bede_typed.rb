# Compile only Bede's first Galar Mine battle over the authenticated G02 bundle.
require "digest"
require "json"
require "fileutils"
require "pathname"
require_relative "../../scripts/regions/GalarRoute3Trainers"
module GameData
  module ClassMethodsSymbols; end
  module InstanceMethods
    def get_property_for_PBS(_);nil;end
  end
  class Item;end
  module Stat
    def self.each_main;end
  end
  class Species;end
  class Move;end
end
def need(v,text);raise text unless v;end
def bytes(root,path,sha,algorithm=:sha256)
  p=Pathname.new(File.join(root,path))
  need(p.file? && !p.symlink? && p.realpath.to_s.start_with?(File.realpath(root)+File::SEPARATOR)&&
    p.size.between?(1,18_000_000),"unexpected catalog path: #{path}")
  raw=p.binread
  actual=algorithm==:git ? Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw) : Digest::SHA256.hexdigest(raw)
  need(actual==sha,"catalog input changed: #{path}")
  raw
end
world,engine,stock,out=ARGV
temp=File.realpath(ENV.fetch("RUNNER_TEMP"))
need(ENV["GITHUB_ACTIONS"]=="true"&&File.realpath(File.dirname(out))==temp&&
  File.realpath(File.dirname(world))==temp&&!File.symlink?(world)&&!File.exist?(out)&&!File.symlink?(out),
  "use fresh hosted scratch only")
{
  "006_Item.rb"=>"94ac69921fb4a3c22c730d5155d3a559a3d6afb5",
  "014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
  "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"
}.each{|file,hash|
  rel="Data/Scripts/010_Data/002_PBS data/"+file
  eval(bytes(engine,rel,hash,:git),TOPLEVEL_BINDING,file,1)
}
world_receipt=File.binread(File.join(world,"receipt.json"),65537)
need(world_receipt.bytesize.between?(1,65536),"invalid G02 world receipt size")
r=JSON.parse(world_receipt)
need(r.values_at("candidate_maps","rekeyed_motostoke","mounted","native","installer")==[18,true,false,false,false],
  "requires exact unmounted 18-map source")
species=Marshal.load(bytes(stock,"Data/species.dat","ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",:git))
moves=Marshal.load(bytes(stock,"Data/moves.dat","698261511dcc72b5403c39da2e9bea0d57d58ebc",:git))
tag=:BLUE_GALAR_MINE_BEDE
key=[tag,"Bede",0]
pbs=File.join(__dir__,"galar_mine_pbs")
roster=File.read(File.join(pbs,"trainers_galar_first_mine.txt"),encoding:"UTF-8")
type=File.read(File.join(pbs,"trainer_types_galar_first_mine.txt"),encoding:"UTF-8")
raw=roster.scan(/^Pokemon = (\w+),(\d+)$/).map{|a,b|[a.to_sym,b.to_i]}
need(raw==[[:SOLOSIS,13],[:GOTHITA,15],[:HATENNA,16]]&&roster.lines.any?{|l|l.strip=="[BLUE_GALAR_MINE_BEDE,Bede]"}&&
  type.lines.map(&:strip).reject{|l|l.empty? || l.start_with?("#")}==
  ["[BLUE_GALAR_MINE_BEDE]","Name = Treinador Pokémon","Gender = Male","BaseMoney = 120"],"wrong first Mine identity")
skills=[%i[ENDEAVOR CONFUSION],%i[PSYBEAM TICKLE POUND],%i[CONFUSION ROUND DISARMINGVOICE]]
need(skills.flatten.all?{|m|moves.key?(m)}&&raw.all?{|sp,_|species.key?(sp)},"species or moves missing from stock")
team=raw.zip(skills).map{|(sp,lv),actions|{species:sp,level:lv,moves:actions}}
rope=:BLUE_GALAR_ESCAPE_ROPE
rope_data=GameData::Item.new(id:rope,real_name:"Corda de Fuga de Galar",real_name_plural:"Cordas de Fuga de Galar",
  pocket:8,price:0,field_use:2,flags:["KeyItem"],consumable:false,
  real_description:"Corda reutilizável para voltar à entrada da Mina de Galar.",pbs_file_suffix:"galar_first_mine")
need(rope_data.is_key_item? && !rope_data.consumed_after_use? && rope_data.field_use==2,"wrong regional rope")
entries={
 "items.dat"=>[rope,rope_data],
 "trainer_types.dat"=>[tag,GameData::TrainerType.new(id:tag,real_name:"Treinador Pokémon",gender:0,
    base_money:120,pbs_file_suffix:"galar_first_mine")],
 "trainers.dat"=>[key,GameData::Trainer.new(id:key,trainer_type:tag,real_name:"Bede",version:0,
    real_lose_text:"Ainda vou provar o meu valor.",items:[],pokemon:team,pbs_file_suffix:"galar_first_mine")]
}
all_extra=entries.transform_values{|id,record|{id=>record}}
type_in=File.read(File.join(__dir__,"galar_gym_pbs","trainer_types_galar_route03.txt"),encoding:"UTF-8")
trainer_in=File.read(File.join(__dir__,"galar_gym_pbs","trainers_galar_route03.txt"),encoding:"UTF-8")
BlueGalarRoute3Trainers::ROWS.each_value do |role,name,row,cash|
  src=type_in.split(/(?=^\[)/).find{|r|r.start_with?("[#{role}]")}
  marker=trainer_in.split(/(?=^\[)/).find{|r|r.start_with?("[#{role},#{name},0]")}
  need(src&&src.match?(/^BaseMoney\s*=\s*#{cash}$/)&&marker,"optional roster lost PBS signature")
  parsed=marker.scan(/^Pokemon\s*=\s*([A-Z]+),(\d+)\s*\n\s+Gender\s*=\s*([MF])$/).
    map{|s,l,g|[s.to_sym,l.to_i,g=="M" ? 0 : 1]}
  need(parsed==row&&row.all?{|sp,_,_|species.key?(sp)},"wrong optional species/gender")
  gender=src.match(/^Gender\s*=\s*(Male|Female)$/)
  label=src.match(/^Name\s*=\s*(.+)$/)
  need(gender&&label,"wrong optional approved trainer type metadata")
  all_extra["trainer_types.dat"][role]||=GameData::TrainerType.new(id:role,real_name:label[1].strip,
    gender:gender[1]=="Female" ? 1 : 0,base_money:cash,skill_level:30,pbs_file_suffix:"galar_route03")
  id=[role,name,0]
  all_extra["trainers.dat"][id]=GameData::Trainer.new(id:id,trainer_type:role,real_name:name,version:0,
    real_lose_text:"Boa luta!",items:[],pokemon:row.map{|sp,lv,g|{species:sp,level:lv,gender:g}},pbs_file_suffix:"galar_route03")
end
need(all_extra["trainers.dat"].size==7&&all_extra["trainer_types.dat"].size==5,"wrong Mine + Route 3 scope")
files=all_extra.to_h do |file,extra|
  rel="Data/"+file
  pin=r.fetch("files").fetch(rel)
  prev=Marshal.load(bytes(world,rel,pin))
  need(prev.is_a?(Hash)&&(prev.keys&extra.keys).empty?,"occupied first Mine trainer namespace")
  body=Marshal.dump(prev.merge(extra))
  roundtrip=Marshal.load(body)
  need(roundtrip.length==prev.length+extra.length&&prev.all?{|id,p|Marshal.dump(p)==Marshal.dump(roundtrip[id])}&&
    extra.all?{|id,record|Marshal.dump(roundtrip[id])==Marshal.dump(record)},"mutation in another trainer slot")
  [file,{data:body,before:pin,after:Digest::SHA256.hexdigest(body),preserved:prev.size}]
end
FileUtils.mkdir(out)
files.each{|file,row|File.binwrite(File.join(out,file),row.delete(:data))}
File.write(File.join(out,"receipt.json"),JSON.generate({world:Digest::SHA256.hexdigest(world_receipt),
  catalogs:files,role:"first_mine_bede",native:false,installer:false,mounted:false})+"\n")
puts "MAPID_GALAR_G03_BEDE_TYPED_CATALOG_OK party=3 reward=1920 prior_catalog_preserved=true native=false"
puts "MAPID_GALAR_G03_ROUTE3_OPTIONAL_TRAINERS_TYPED_OK trainers=6 no_stock_changes=true native=false"
