# Merge only disjoint, authenticated three-gym and Sonia catalog additions.
require "digest"
require "json"
require_relative "../../scripts/regions/GalarFirstThreeGyms"
require_relative "../../scripts/regions/GalarHulburyRetaliateGift"
module GameData
  module ClassMethodsSymbols;end
  module InstanceMethods
    def get_property_for_PBS(_);nil;end
  end
  class Move;end
  module Stat
    def self.each_main;end
  end
end
def ck(ok,msg);raise msg unless ok;end
def sha(b);Digest::SHA256.hexdigest(b);end
def rfile(folder,rel,pin,git=false)
  path=File.join(folder,rel)
  ck(File.file?(path)&&!File.symlink?(path)&&File.realpath(path).start_with?(File.realpath(folder)+File::SEPARATOR)&&
     File.size(path).between?(1,18_000_000),"unexpected catalog input "+rel)
  raw=File.binread(path)
  actual=git ? Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw) : sha(raw)
  ck(actual==pin,"changed catalog "+rel)
  raw
end
world,first_three,lunch,engine,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
ck(ENV["GITHUB_ACTIONS"]=="true"&&[world,first_three,lunch,out].all?{|p|
    File.realpath(File.dirname(p))==tmp&&!File.symlink?(p)
  }&&!File.exist?(out),"scratch only")
{"006_Item.rb"=>"94ac69921fb4a3c22c730d5155d3a559a3d6afb5",
 "014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |name,h|
   key="Data/Scripts/010_Data/002_PBS data/"+name
   eval(rfile(engine,key,h,true),TOPLEVEL_BINDING,key,1)
end
read=->(d){File.binread(File.join(d,"receipt.json"),65537)}
wb,first_b,lunch_b=[world,first_three,lunch].map{|p|read.call(p)}
ck([wb,first_b,lunch_b].all?{|b|b.bytesize.between?(1,65536)},"bad cohort")
w,first,retal=[wb,first_b,lunch_b].map{|raw|JSON.parse(raw)}
ck(w.values_at("candidate_maps","typed_route5_installed_in_candidate","native","mounted","installer")==
 [24,true,false,false,false]&&first.values_at("world","teams","tm_rewards","native","installer","mounted")==
 [sha(wb),3,3,false,false,false]&&retal.values_at("world","scope","native","installer","mounted")==
 [sha(wb),"hulbury-retaliate",false,false,false],"unrelated trainer or TM sources")
g=BlueGalarFirstThreeGyms
expected={
 "trainer_types.dat"=>g::TRAINERS.values.map(&:first),
 "trainers.dat"=>g::TRAINERS.values,
 "items.dat"=>g::REWARDS.values
}
Dir.mkdir(out)
result={}
expected.each do |filename,add_keys|
  rel="Data/"+filename
  pin=w["files"].fetch(rel)
  cert=first["files"].fetch(filename)
  ck(pin==cert["before"],"gym records not derived from this world")
  raw=rfile(world,rel,pin)
  old=Marshal.load(raw)
  after_bytes=rfile(first_three,filename,cert["after"])
  made=Marshal.load(after_bytes)
  ck(made.size==old.size+3&&old.all?{|k,v|Marshal.dump(v)==Marshal.dump(made.fetch(k))}&&
     (made.keys-old.keys).sort==add_keys.sort,"unrelated gym changes")
  if filename=="items.dat"
    ck(pin==retal["items_before"],"lunch records not derived from same world")
    rs=Marshal.load(rfile(lunch,"items.dat",retal["items_after"]))
    key=BlueGalarHulburyRetaliateGift::ITEM
    ck(rs.size==old.size+1&&!old.key?(key)&&!made.key?(key)&&
        old.all?{|k,v|Marshal.dump(v)==Marshal.dump(rs.fetch(k))},"lunch payload shadows an item")
    own=rs.fetch(key)
    whirl=made.fetch(g::REWARDS.fetch(:nessa))
    ck([own.move,own.field_use,own.consumable]==[:RETALIATE,3,false]&&
       [whirl.move,whirl.field_use,whirl.consumable]==[:WHIRLPOOL,3,false]&&
       [old.fetch(:TM79).move,old.fetch(:TM79).field_use]==[:DARKPULSE,5]&&
       [old.fetch(:TM36).move,old.fetch(:TM36).field_use]==[:SLUDGEBOMB,5],
       "scoped machines must not replace original TR identities")
    made[key]=own
    after_bytes=Marshal.dump(made)
    add_keys=add_keys+[key]
  end
  fresh=Marshal.load(after_bytes)
  ck((fresh.keys-old.keys).sort==add_keys.sort&&old.all?{|k,v|Marshal.dump(v)==Marshal.dump(fresh.fetch(k))},
    "non-scope catalog change after normalization")
  File.binwrite(File.join(out,filename),after_bytes)
  result[rel]={before:pin,after:sha(after_bytes),new:add_keys.size}
end
File.binwrite(File.join(out,"receipt.json"),JSON.generate({world:sha(wb),first_three:sha(first_b),lunch:sha(lunch_b),
  files:result,tm36_legacy:"SLUDGEBOMB",tm79_legacy:"DARKPULSE",combined_gym_and_lunch:true,
  native:false,mounted:false,installer:false})+"\n")
puts "MAPID_GALAR_G03_HULBURY_GYM_LUNCH_TABLES_MERGED_OK gym_teams=3 scoped_tms=4 stock_unchanged=true native=false"
