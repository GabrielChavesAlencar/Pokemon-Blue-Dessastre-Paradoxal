# Compile the scoped reusable Retaliate reward; never replace stock TM79.
require "digest"
require "json"
require_relative "../../scripts/regions/GalarHulburyRetaliateGift"
module GameData
  module ClassMethodsSymbols;end
  module InstanceMethods
    def get_property_for_PBS(_);nil;end
  end
  class Move;end
end
def check(v,msg);raise ArgumentError,msg unless v;end
def sha(b);Digest::SHA256.hexdigest(b);end
def checked(path,digest,git=false)
  check(File.file?(path)&&!File.symlink?(path)&&File.size(path).between?(1,16_000_000),"missing input: "+path)
  b=File.binread(path)
  h=git ? Digest::SHA1.hexdigest("blob #{b.bytesize}\0"+b) : sha(b)
  check(h==digest,"modified item input "+path)
  b
end
world,stock,engine,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
check(ENV["GITHUB_ACTIONS"]=="true"&&[world,out].all?{|p|File.realpath(File.dirname(p))==tmp&&!File.symlink?(p)}&&
 !File.exist?(out),"detached scoped world only")
source=File.join(engine,"Data/Scripts/010_Data/002_PBS data/006_Item.rb")
eval(checked(source,"94ac69921fb4a3c22c730d5155d3a559a3d6afb5",true),TOPLEVEL_BINDING,source,1)
world_raw=File.binread(File.join(world,"receipt.json"),65537)
check(world_raw.bytesize.between?(1,65536),"wrong world receipt")
w=JSON.parse(world_raw)
check(w.values_at("candidate_maps","rekeyed_hulbury","native","mounted","installer")==[24,true,false,false,false],
  "Retaliate must extend exact 24-map candidate")
moves=Marshal.load(checked(File.join(stock,"Data/moves.dat"),"698261511dcc72b5403c39da2e9bea0d57d58ebc",true))
check(moves.key?(:RETALIATE)&&moves.key?(:DARKPULSE),"missing exact machine move")
rel="Data/items.dat";pin=w.fetch("files").fetch(rel)
original=Marshal.load(checked(File.join(world,rel),pin))
old=original[:TM79]
check(old&&[old.id,old.move,old.field_use]==[:TM79,:DARKPULSE,5]&&old.pocket.is_a?(Integer)&&old.pocket>0,
  "legacy TM79 no longer resolves to Dark Pulse")
id=BlueGalarHulburyRetaliateGift::ITEM
existing=original.values.select{|x|x.respond_to?(:move)&&x.move==:RETALIATE}
check(existing.empty?&&!original.key?(id),"already-mounted Retaliate candidate; inspect and reuse")
new_item=GameData::Item.new(id:id,real_name:"MT79 de Galar",real_name_plural:"MT79 de Galar",
  pocket:old.pocket,price:0,field_use:3,consumable:false,move: :RETALIATE,
  real_description:"Ensina Retaliate. Uma recompensa da Sonia em Hulbury.",pbs_file_suffix:"galar_hulbury_reward")
bytes=Marshal.dump(original.merge(id=>new_item))
catalog=Marshal.load(bytes)
gift=catalog.fetch(id)
check([gift.id,gift.move,gift.field_use,gift.consumable,gift.pocket]==[id,:RETALIATE,3,false,old.pocket]&&
  catalog.length==original.length+1&&original.all?{|k,v|Marshal.dump(v)==Marshal.dump(catalog.fetch(k))},
  "legacy machine or another item changed")
Dir.mkdir(out)
File.binwrite(File.join(out,"items.dat"),bytes)
File.binwrite(File.join(out,"receipt.json"),JSON.generate({scope:"hulbury-retaliate",world:sha(world_raw),
  legacy:{id:"TM79",moves:"DARKPULSE",field_use:5},new:{id:id,move:"RETALIATE",field_use:3,consumable:false},
  items_before:pin,items_after:sha(bytes),native:false,installer:false,mounted:false})+"\n")
puts "MAPID_GALAR_G03_HULBURY_RETALIATE_PBS_OK legacy=TM79_DARKPULSE regional=RETALIATE reusable=true native=false"
