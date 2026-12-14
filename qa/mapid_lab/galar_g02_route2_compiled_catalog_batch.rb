require "digest"
require "json"
require "fileutils"
require "pathname"
module GameData
  module ClassMethodsSymbols; end
  module InstanceMethods
    def get_property_for_PBS(_); nil; end
  end
  module Stat
    # This locked source has no explicit IV or EV hashes. Default values apply
    # when the engine instantiates the trainer's party.
    def self.each_main; end
  end
  class Species; end
  class Move; end
end

def check(ok,m); raise m unless ok;end
def verified(path,blob)
  p=Pathname.new(path)
  check(p.file?&&!p.symlink?&&p.size.between?(1,18_000_000),"unsafe compiler input")
  raw=p.binread
  check(Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw)==blob,"wrong binary or PBS identity: #{p.basename}")
  raw
end
base_dir,ess,first,legacy,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
check(ENV["GITHUB_ACTIONS"]=="true"&&!File.exist?(out)&&!File.symlink?(out)&&
      File.realpath(File.dirname(out))==tmp&&File.realpath(first).start_with?(tmp+File::SEPARATOR),
      "hosted clean build only")
cls_dir=File.join(ess,"Data/Scripts/010_Data/002_PBS data")
{"006_Item.rb"=>"94ac69921fb4a3c22c730d5155d3a559a3d6afb5",
 "014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |name,sha|
  spec=File.join(cls_dir,name)
  eval(verified(spec,sha),TOPLEVEL_BINDING,spec)
end
pins={
 "trainer_types.dat"=>"f21d3c70fb87eb589048d04bb3acb0510166b28d",
 "trainers.dat"=>"591a6285f842f627c43791a0cecede66d9f2b970",
 "items.dat"=>"a95f40c9ae7e7b6616d2b2de181946a4f46fa42c",
 "species.dat"=>"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",
 "moves.dat"=>"698261511dcc72b5403c39da2e9bea0d57d58ebc"
}
data=pins.to_h{|f,p|[f,Marshal.load(verified(File.join(base_dir,"Data",f),p))]}
types,trainers,items,species,moves=data.values_at("trainer_types.dat","trainers.dat","items.dat","species.dat","moves.dat")
def serialized_equal?(a,b)
  Marshal.dump(a)==Marshal.dump(b)
end
first_report=JSON.parse(File.binread(File.join(first,"receipt.json")))
overlap={"trainer_types.dat"=>types,"trainers.dat"=>trainers}
first_data={}
overlap.each do |file,stock|
  raw=File.binread(File.join(first,file))
  row=first_report.fetch("catalogs").fetch(file)
  count=file=="trainers.dat" ? 3 : 1
  check(Digest::SHA256.hexdigest(raw)==row.fetch("sha256")&&row.fetch("added_rows")==count,
        "unrecognized initial rival catalog")
  h=Marshal.load(raw)
  check(stock.all?{|k,v|h.key?(k)&&serialized_equal?(h.fetch(k),v)}&&h.size==stock.size+count,
        "first rival build overwrote a stock entry")
  first_data[file]=h
end
logical=File.join(legacy,"qa/mapid_lab/galar_g02_native_route02_catalog.rb")
check(File.file?(logical)&&!File.symlink?(logical),"historic native reference missing")
eval(verified(logical,"78f224f5ffc5102f7d3f66062f77dd36aa613e8c"),TOPLEVEL_BINDING,logical)
ref=BlueGalarG02NativeCatalog
def pbs(path)
  rows={}
  now=nil
  File.foreach(path,encoding:"UTF-8") do |raw|
    line=raw.strip
    next if line.empty?||line.start_with?("#")
    if (m=/\A\[([^\]]+)\]\z/.match(line))
      now=m[1].split(",")
      check(!rows.key?(now),"duplicate authored PBS key")
      rows[now]=[]
    else
      k,v=line.split("=",2).map(&:strip)
      check(k&&v&&!v.empty?&&now,"invalid PBS line")
      rows.fetch(now)<<[k,v]
    end
  end
  rows
end
leaf=File.join(__dir__,"galar_route02_pbs")
tml=pbs(File.join(leaf,"trainer_types_galar_route02.txt"))
trows={}
tml.each do |(id),properties|
  k=id.to_sym
  v=properties.to_h
  check(!trows.key?(k)&&ref::TYPE_NAMES.include?(k)&&properties.map(&:first)==%w[Name Gender BaseMoney],
        "wrong trainer type scope")
  sex={"Male"=>0,"Female"=>1}.fetch(v.fetch("Gender"))
  trows[k]=GameData::TrainerType.new(id:k,real_name:v.fetch("Name"),gender:sex,
    base_money:Integer(v.fetch("BaseMoney"),10),pbs_file_suffix:"galar_route02")
end
check(trows.keys.sort==ref::TYPE_NAMES.sort,"wrong complete type set")
train={}
pbs(File.join(leaf,"trainers_galar_route02.txt")).each do |header,fields|
  type,name,version=header[0].to_sym,header[1],Integer(header[2]||"0",10)
  key=[type,name,version]
  money,witness=ref::TRAINERS.fetch(key)
  play=fields.each_slice(2).map do |(mon,entry),(mv,contents)|
    check(mon=="Pokemon"&&mv=="Moves","trainer PBS ordering differs")
    sp,lv=entry.split(","); s=sp.to_sym; level=Integer(lv,10); ms=contents.split(",").map(&:to_sym)
    check(species.key?(s)&&ms.all?{|j|moves.key?(j)}&&level.between?(1,100),"incompatible real member")
    {species:s,level:level,moves:ms}
  end
  check(!train.key?(key)&&play.map{|r|r.values_at(:species,:level,:moves)}==witness&&
    trows.fetch(type).base_money*play.map{|q|q[:level]}.max==money,
    "historically tested Route 2 party or cash changed")
  train[key]=GameData::Trainer.new(id:key,trainer_type:type,real_name:name,version:version,items:[],
    real_lose_text:"Vou continuar treinando.",pokemon:play,pbs_file_suffix:"galar_route02")
end
check(train.keys.sort_by(&:to_s)==ref::TRAINERS.keys.sort_by(&:to_s),"wrong complete team set")
gifts={}
pbs(File.join(leaf,"items_galar_route02.txt")).each do |(id),fields|
  key=id.to_sym; v=fields.to_h
  check(fields.size==v.size&&!gifts.key?(key)&&ref::ITEM_NAMES.include?(key)&&v.fetch("Price")=="0","wrong unique item")
  move=v["Move"]&.to_sym
  pocket=Integer(v.fetch("Pocket"),10)
  check(move ? (moves.key?(move)&&v["FieldUse"]=="TM"&&pocket==9&&!v.key?("Flags")) :
    (v["Flags"]=="KeyItem"&&pocket==8&&!v.key?("FieldUse")),"item semantics changed")
  gifts[key]=GameData::Item.new(id:key,real_name:v.fetch("Name"),real_name_plural:v.fetch("NamePlural"),
    pocket:pocket,price:0,move:move,field_use:move ? 3 : 0,flags:move ? [] : ["KeyItem"],
    real_description:v.fetch("Description"),pbs_file_suffix:"galar_route02")
  check(!gifts[key].consumable,"Route 2 item not durable")
end
check(gifts.keys.sort==ref::ITEM_NAMES.sort&&items.fetch(:TM57).move==:CHARGEBEAM&&
      items.fetch(:TM69).move==:ROCKPOLISH,"existing TM ownership changed")
FileUtils.mkdir(out)
checks={}
[["trainer_types.dat",first_data.fetch("trainer_types.dat"),trows],
 ["trainers.dat",first_data.fetch("trainers.dat"),train],
 ["items.dat",items,gifts]].each do |name,old,add|
  check((old.keys&add.keys).empty?,"compiled key collision")
  blob=Marshal.dump(old.merge(add))
  got=Marshal.load(blob)
  check(got.keys==old.keys+add.keys&&[old,add].all?{|set|set.all?{|k,v|serialized_equal?(got.fetch(k),v)}},
        "stock or first Hop entry changed")
  File.binwrite(File.join(out,name),blob)
  checks[name]={"sha256"=>Digest::SHA256.hexdigest(blob),"new"=>add.size,"old"=>old.size}
end
File.write(File.join(out,"receipt.json"),JSON.generate({"catalogs"=>checks,"native"=>false,
  "mounted"=>false,"installer"=>false,"preserved_first_hop"=>true,"stock_changed"=>0})+"\n")
puts "MAPID_GALAR_G02_ROUTE2_COMPILED_CATALOG_BATCH_OK types=3 trainers=6 items=5 first_hop_preserved=true native=false"
