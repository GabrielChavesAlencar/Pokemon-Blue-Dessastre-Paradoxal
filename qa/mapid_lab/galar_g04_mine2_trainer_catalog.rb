# Compile detached Mine 2 and second Motostoke opponent records. No battle launch.
require "digest"
require "json"
require "fileutils"
require "pathname"
require_relative "../../scripts/regions/GalarMine2Story"
require_relative "../../scripts/regions/GalarMine2SceneBridge"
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
world,corridor,engine,stock,out=ARGV
tmp=File.realpath(ENV.fetch("RUNNER_TEMP"))
need(ENV["GITHUB_ACTIONS"]=="true"&&[world,corridor,out].all?{|p|
  File.realpath(File.dirname(p))==tmp&&!File.symlink?(p)}&&!File.exist?(out),"fresh hosted source only")
{
  "014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
  "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"
}.each do |file,hash|
  path="Data/Scripts/010_Data/002_PBS data/"+file
  eval(bytes(engine,path,hash,:git),TOPLEVEL_BINDING,file,1)
end
receipt=File.binread(File.join(world,"receipt.json"),262145)
delta=File.binread(File.join(corridor,"receipt.json"),262145)
need([receipt,delta].all?{|b|b.bytesize.between?(1,262144)},"oversized proof")
w=JSON.parse(receipt);d=JSON.parse(delta)
need(w.values_at("candidate_maps","typed_first_three_and_lunch","expanded_boot_permitted","native","installer")==
  [28,true,false,false,false]&&d.values_at("base","map_count","native","armed","installer")==
  [Digest::SHA256.hexdigest(receipt),30,false,false,false],"invalid world or corridor")
need(d["mine_story_actions"].keys.sort==%w[bede francis kabu vincent yell yvonne],"missing physical seats")
species=Marshal.load(bytes(stock,"Data/species.dat","ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",:git))
s=BlueGalarMine2Story
# Captured from the original battles, not first Mine Bede or the ceremony hotel stay.
# https://marriland.com/sword-shield/walkthrough/fire-badge/galar-mine-no-2/
# https://marriland.com/sword-shield/walkthrough/fire-badge/motostoke-2nd-visit/
workers=BlueGalarMine2SceneBridge::OPTIONAL.transform_values{|row|row.map{|sp,level|[sp,:base,level]}}
rows={
  bede:[:BLUE_GALAR_MINE2_BEDE,"Bede",0,0,120,s::BEDE,[0,1,1,0],2760],
  francis:[:BLUE_GALAR_MINE2_WORKER,"Francis",0,0,100,workers[:francis],[0],2100],
  yvonne:[:BLUE_GALAR_MINE2_WORKER_F,"Yvonne",0,1,100,workers[:yvonne],[1,0],2100],
  vincent:[:BLUE_GALAR_MINE2_RAIL,"Vincent",0,0,120,workers[:vincent],[0,0],2760],
  yell_a:[:BLUE_GALAR_MINE2_YELL_F,"Recruta",0,1,80,s::YELL[0],[1,0],nil],
  yell_b:[:BLUE_GALAR_MINE2_YELL,"Recruta",0,0,80,s::YELL[1],[0,0],nil],
  marnie:[:BLUE_GALAR_BUDEW_MARNIE,"Marnie",0,1,120,s::MARNIE,[1,1,1],3120]
}
types={};trainers={};trace={}
rows.each do |role,(type,name,version,gender,cash,roster,sex,expected)|
  need(roster.size==sex.size&&(!expected||cash*roster.map(&:last).max==expected),"incorrect captured roster or payout")
  set=roster.zip(sex).map do |(sp,form,level),mon_gender|
    nr=form==:galarian ? 1 : 0
    base=species[sp]
    registered=nr==0 ? base : species[:"#{sp}_#{nr}"]
    need(base&&registered && registered.instance_variable_get(:@species)==sp&&
      registered.instance_variable_get(:@form)==nr&&[:base,:full_belly,:galarian].include?(form)&&
      level.between?(20,26),"missing exact species/form: #{sp}/#{form}")
    {species:sp,form:nr,level:level,gender:mon_gender}
  end
  label=case role
  when :francis,:yvonne then "Trabalhador"
  when :vincent then "Funcionário da Ferrovia"
  when :yell_a,:yell_b then "Recruta da Equipe Yell"
  else "Treinador Pokémon"
  end
  types[type]=GameData::TrainerType.new(id:type,real_name:label,gender:gender,base_money:cash,pbs_file_suffix:"galar_mine2")
  id=[type,name,version]
  trainer=GameData::Trainer.new(id:id,trainer_type:type,real_name:name,version:version,items:[],pokemon:set,
    real_lose_text:"Boa batalha.",pbs_file_suffix:"galar_mine2")
  need(trainer.pokemon==set,"constructor changed exact form/level")
  trainers[id]=trainer
  trace[role]={id:id,party:set,payout_reference:expected}
end
FileUtils.mkdir(out)
pins={"trainer_types.dat"=>types,"trainers.dat"=>trainers}.to_h do |f,added|
  rel="Data/"+f
  previous=w.fetch("files").fetch(rel)
  base=Marshal.load(bytes(world,rel,previous))
  need((base.keys&added.keys).empty?,"would replace existing catalog")
  raw=Marshal.dump(base.merge(added))
  copy=Marshal.load(raw)
  need(copy.size==base.size+added.size&&base.all?{|k,v|Marshal.dump(v)==Marshal.dump(copy.fetch(k))}&&
    added.all?{|k,v|Marshal.dump(v)==Marshal.dump(copy.fetch(k))},"previous opponent changed")
  File.binwrite(File.join(out,f),raw)
  [f,{before:previous,after:Digest::SHA256.hexdigest(raw),added:added.size}]
end
File.write(File.join(out,"receipt.json"),JSON.generate({
  corridor:Digest::SHA256.hexdigest(delta),catalogs:pins,rows:trace,party_sharing:false,battles_mounted:false,
  card_registered:false,payout_runtime_validated:false,native:false,installer:false})+"\n")
puts "MAPID_GALAR_G04_MINE2_TRAINERS_DETACHED_OK trainers=7 bede_party=4 galarian_ponyta=true earlier_bede_unchanged=true native=false"
