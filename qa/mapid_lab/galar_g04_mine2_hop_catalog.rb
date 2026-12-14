# Compile three exact stock Hop partner variants over the sealed Mine 2 catalog.
require "digest"
require "json"
require "fileutils"
require "pathname"
require_relative "../../scripts/regions/GalarMine2Story"
require_relative "../../scripts/regions/GalarMine2YellOpponent"
require_relative "../../scripts/regions/GalarMine2HopAlly"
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
  class Ability;end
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

catalog,engine,stock,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
need(ENV["GITHUB_ACTIONS"]=="true"&&[catalog,out].all?{|p|File.realpath(File.dirname(p))==tmp&&!File.symlink?(p)}&&
  !File.exist?(out),"fresh hosted source only")
{"014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |file,hash|
  eval(bytes(engine,"Data/Scripts/010_Data/002_PBS data/"+file,hash,:git),TOPLEVEL_BINDING,file,1)
end
receipt=File.binread(File.join(catalog,"receipt.json"),262145)
need(receipt.bytesize.between?(1,262144),"oversized catalog proof")
r=JSON.parse(receipt)
need(r.values_at("native","installer","battles_mounted")==[false,false,false]&&r["rows"].size==7,"wrong catalog")
species=Marshal.load(bytes(stock,"Data/species.dat","ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",:git))
moves=Marshal.load(bytes(stock,"Data/moves.dat","698261511dcc72b5403c39da2e9bea0d57d58ebc",:git))
abilities=Marshal.load(bytes(stock,"Data/abilities.dat","9530a79f615f89518861135fe5abec4f4bf9b995",:git))
type=:BLUE_GALAR_MINE2_HOP
actor=GameData::TrainerType.new(id:type,real_name:"Treinador Pokémon",gender:0,
   base_money:0,pbs_file_suffix:"galar_mine2_hop_ally")
skills={
  WOOLOO:[:RUNAWAY,%i[TACKLE GROWL DEFENSECURL DOUBLEKICK]],
  CORVISQUIRE:[:UNNERVE,%i[PLUCK FURYATTACK LEER PECK]],
  DRIZZILE:[:TORRENT,%i[SUCKERPUNCH TEARFULLOOK BIND WATERPULSE]],
  THWACKEY:[:OVERGROW,%i[DOUBLEHIT RAZORLEAF SCREECH TAUNT]],
  RABOOT:[:BLAZE,%i[FLAMECHARGE DOUBLEKICK QUICKATTACK EMBER]]
}.freeze
variants=[:GROOKEY,:SCORBUNNY,:SOBBLE].each_with_index.to_h
regs=variants.to_h do |initial,version|
  team=BlueGalarMine2YellOpponent.hop_party(initial).map do |sp,level|
    ability,mv=skills.fetch(sp)
    need(species.key?(sp)&&abilities.key?(ability)&&BlueGalarMine2HopAlly::ABILITIES[sp]==ability&&
      mv.uniq.size==4&&mv.all?{|m|moves.key?(m)},"invalid Hop move or ability: #{sp}")
    {species:sp,level:level,gender:0,form:0,moves:mv}
  end
  k=[type,"Hop",version]
  record=GameData::Trainer.new(id:k,trainer_type:type,real_name:"Hop",version:version,items:[],pokemon:team,
   real_lose_text:"",pbs_file_suffix:"galar_mine2_hop_ally")
  need(record.pokemon==team,"stock constructor changed partner")
  [k,record]
end
FileUtils.mkdir(out)
files={"trainer_types.dat"=>{type=>actor},"trainers.dat"=>regs}.to_h do |name,extra|
  before=r.fetch("catalogs").fetch(name).fetch("after")
  prior=Marshal.load(bytes(catalog,name,before))
  need((prior.keys&extra.keys).empty?,"existing trainer replaced")
  raw=Marshal.dump(prior.merge(extra))
  readback=Marshal.load(raw)
  need(readback.size==prior.size+extra.size&&prior.all?{|k,v|Marshal.dump(v)==Marshal.dump(readback.fetch(k))}&&
     extra.all?{|k,v|Marshal.dump(v)==Marshal.dump(readback.fetch(k))},"Hop catalog altered existing trainers")
  File.binwrite(File.join(out,name),raw)
  [name,{before:before,after:Digest::SHA256.hexdigest(raw),added:extra.size}]
end
File.write(File.join(out,"receipt.json"),JSON.generate({base:Digest::SHA256.hexdigest(receipt),
  variants:variants,trainer_type:type,catalogs:files,not_an_opponent:true,native:false,installer:false})+"\n")
puts "MAPID_GALAR_G04_MINE2_HOP_TYPED_ALLIES_OK variants=3 distinct_moves=5 existing_trainers_preserved=true native=false"
