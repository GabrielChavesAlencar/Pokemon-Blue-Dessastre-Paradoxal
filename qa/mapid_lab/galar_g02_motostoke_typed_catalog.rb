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
base,ess,previous,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
check(ENV["GITHUB_ACTIONS"]=="true"&&!File.exist?(out)&&!File.symlink?(out)&&
      File.realpath(File.dirname(out))==tmp&&File.realpath(previous).start_with?(tmp+File::SEPARATOR),
      "hosted fresh Motostoke build only")
cls_dir=File.join(ess,"Data/Scripts/010_Data/002_PBS data")
{"006_Item.rb"=>"94ac69921fb4a3c22c730d5155d3a559a3d6afb5",
 "014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |n,sha|
  path=File.join(cls_dir,n)
  eval(verified(path,sha),TOPLEVEL_BINDING,path)
end
species=Marshal.load(verified(File.join(base,"Data/species.dat"),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d"))
moves=Marshal.load(verified(File.join(base,"Data/moves.dat"),"698261511dcc72b5403c39da2e9bea0d57d58ebc"))
r=JSON.parse(File.binread(File.join(previous,"receipt.json")))
check(r.values_at("native","mounted","installer","preserved_first_hop","stock_changed")==[false,false,false,true,0],
      "previous Route 2 roster not the reviewed candidate")
counts={"trainers.dat"=>6,"trainer_types.dat"=>3,"items.dat"=>5}
old=counts.to_h do |name,n|
  blob=File.binread(File.join(previous,name))
  check(r["catalogs"][name]["sha256"]==Digest::SHA256.hexdigest(blob)&&r["catalogs"][name]["new"]==n,"bad base catalog")
  [name,Marshal.load(blob)]
end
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

ps=File.join(__dir__,"galar_motostoke_pbs")
ref=JSON.parse(File.binread(File.join(__dir__,"galar_motostoke_opening_reference.json")))
a,b,h=%i[BLUE_GALAR_BUDEW_YELL_A BLUE_GALAR_BUDEW_YELL_B BLUE_GALAR_BUDEW_HOP_ALLY]
types={}
pbs(File.join(ps,"trainer_types_galar_motostoke.txt")).each do |header,props|
  check(header.size==1&&props.map(&:first)==%w[Name Gender BaseMoney],"authored trainer type shape")
  tag=header[0].to_sym
  v=props.to_h
  check([a,b,h].include?(tag)&&!types.key?(tag)&&v["BaseMoney"]=="80","trainer type out of scope")
  types[tag]=GameData::TrainerType.new(id:tag,real_name:v.fetch("Name"),gender:{"Male"=>0,"Female"=>1}.fetch(v["Gender"]),
    base_money:80,pbs_file_suffix:"galar_motostoke")
end
check(types.size==3,"missing first-night trainer types")
expected={}
[[a,b,0,ref["hotel"]["first"]],[a,b,1,ref["hotel"]["multi"]]].each do |left,right,version,foes|
  [left,right].zip(foes).each do |tag,(sp,form,level,cash,_scope)|
    check(cash==80*level,"changed payout")
    expected[[tag,"Recruta",version]]=[{species:sp.to_sym,level:level}.merge(form==0 ? {} : {form:form})]
  end
end
%w[GROOKEY SCORBUNNY SOBBLE].each_with_index do |starter,ver|
  expected[[h,"Hop",ver]]=(ref["hotel"]["ally_core"]+[ref["hotel"]["ally_last"].fetch(starter)]).map{|sp,lv,ms|
    {species:sp.to_sym,level:lv,moves:ms.map(&:to_sym)}}
end
train={}
pbs(File.join(ps,"trainers_galar_motostoke.txt")).each do |header,fields|
  key=[header.fetch(0).to_sym,header.fetch(1),Integer(header[2]||"0",10)]
  mons=[]
  fields.each do |k,v|
    case k
    when "Pokemon"
      sp,level=v.split(","); sym=sp.to_sym
      check(species.key?(sym)&&Integer(level,10).between?(1,100),"unknown native species or level")
      mons<<{species:sym,level:Integer(level,10)}
    when "Form"
      p=mons.last
      form=Integer(v,10)
      check(p&&!p.key?(:form)&&form==1&&p[:species]==:ZIGZAGOON&&
        species.values.any?{|spec|spec.instance_variable_get(:@species)==:ZIGZAGOON&&spec.instance_variable_get(:@form)==form},
        "invalid native form")
      p[:form]=form
    when "Moves"
      p=mons.last;ms=v.split(",").map(&:to_sym)
      check(p&&!p.key?(:moves)&&ms.size.between?(1,4)&&ms.all?{|m|moves.key?(m)},"invalid authored move")
      p[:moves]=ms
    else raise "unexpected PBS entry"
    end
  end
  check(!train.key?(key)&&expected[key]==mons,"authored party disagrees with the reference")
  train[key]=GameData::Trainer.new(id:key,trainer_type:key[0],real_name:key[1],version:key[2],items:[],
    real_lose_text:"Vou sair da frente.",pokemon:mons,pbs_file_suffix:"galar_motostoke")
end
check(train.size==7&&train.keys.all?{|k|expected.key?(k)},"expected seven authored first-night parties")
rival=:BLUE_GALAR_MOTOSTOKE_R03_HOP
original=ref.fetch("post_ceremony_hop")
check(original.values_at("core","starter_level","win_cash","battle_role")==[
  [["WOOLOO",11],["ROOKIDEE",12]],14,1120,"opponent_not_partner"],"wrong post-ceremony roster")
types[rival]=GameData::TrainerType.new(id:rival,real_name:"Treinador Pokémon",gender:0,
  base_money:80,pbs_file_suffix:"galar_motostoke")
%i[SOBBLE GROOKEY SCORBUNNY].each_with_index do |sp,version|
  rows=original.fetch("core").map{|m,lv|{species:m.to_sym,level:lv}}+[{species:sp,level:14}]
  check(rows.all?{|m|species.key?(m[:species])},"missing native rival species")
  key=[rival,"Hop",version]
  train[key]=GameData::Trainer.new(id:key,trainer_type:rival,real_name:"Hop",version:version,items:[],
    real_lose_text:"Vou treinar mais!",pokemon:rows,pbs_file_suffix:"galar_motostoke")
end
key=:BLUE_GALAR_LEON_LEAGUE_CARD
record=pbs(File.join(ps,"items_galar_motostoke.txt"))
check(record.keys==[[key.to_s]],"wrong card id")
v=record.fetch([key.to_s]).to_h
check(v.values_at("Pocket","Price","Flags")==["8","0","KeyItem"]&&!v.key?("FieldUse"),"card must not act as a tool")
item=GameData::Item.new(id:key,real_name:v.fetch("Name"),real_name_plural:v.fetch("NamePlural"),pocket:8,
    price:0,field_use:0,flags:["KeyItem"],real_description:v.fetch("Description"),pbs_file_suffix:"galar_motostoke")
check(!item.consumable&&old["items.dat"].key?(:POKEMONBOXLINK)&&
    [:MIRACLESEED,:CHARCOAL,:MYSTICWATER].all?{|k|old["items.dat"].key?(k)},"stock items required by Motostoke changed")
FileUtils.mkdir(out)
files={}
{"trainer_types.dat"=>types,"trainers.dat"=>train,"items.dat"=>{key=>item}}.each do |name,rows|
  base_rows=old.fetch(name)
  check((base_rows.keys&rows.keys).empty?,"already-owned stock key collision: "+name)
  fresh=base_rows.merge(rows)
  blob=Marshal.dump(fresh);read=Marshal.load(blob)
  check(read.keys==fresh.keys&&fresh.all?{|k,rec|Marshal.dump(read.fetch(k))==Marshal.dump(rec)},
        "native-shaped marshal round trip changed the catalog")
  File.binwrite(File.join(out,name),blob)
  files[name]={sha256:Digest::SHA256.hexdigest(blob),introduced:rows.size,unchanged:base_rows.size}
end
File.write(File.join(out,"receipt.json"),JSON.generate({files:files,stock_preserved:true,route2_preserved:true,
  native:false,mounted:false,installer:false,partner_active:false})+"\n")
puts "MAPID_GALAR_G02_MOTOSTOKE_TYPED_CATALOG_OK types=4 parties=10 card=1 no_stock_changes=true native=false"
puts "MAPID_GALAR_G02_POST_CEREMONY_HOP_ROSTERS_OK variants=3 cash=1120 role=opponent native=false"
