# Scope: Route 6 and original Stow trainer records; no battles mounted.
require "digest"
require "json"
require_relative "../../scripts/regions/GalarFirstThreeGyms"
require_relative "../../scripts/regions/GalarStowArenaCast"
require_relative "../../scripts/regions/GalarRoute6Story"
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
world,stock,engine,yell,out=ARGV
scratch=File.realpath(ENV.fetch("RUNNER_TEMP"))
need(ENV["GITHUB_ACTIONS"]=="true"&&[world,yell,out].all?{|p|File.realpath(File.dirname(p))==scratch&&!File.symlink?(p)}&&
     !File.exist?(out),"detached hosted assembly only")
{"014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |name,h|
  bytes=pin(File.join(engine,"Data/Scripts/010_Data/002_PBS data",name),h,true)
  eval(bytes,TOPLEVEL_BINDING,name,1)
end
raw=File.binread(File.join(world,"receipt.json"),262145)
need(raw.bytesize.between?(1,262144),"wrong source manifest size")
w=JSON.parse(raw)
need(w.values_at("maps","cup_story_parties","native","installer","launch_permitted","active_bindings")==[46,14,false,false,false,false],"expected sealed 46-map Cup source")
base=%w[trainer_types.dat trainers.dat].to_h do |p|
  [p,Marshal.load(pin(File.join(world,"Data",p),w.fetch("files").fetch("Data/"+p)))]
end
need(BlueGalarFirstThreeGyms::TRAINERS.values.all?{|id|base["trainers.dat"].key?(id)},"first three campaign leaders not retained")
need(base["trainers.dat"].keys.count{|a|a.is_a?(Array)&&a[0].to_s.start_with?("BLUE_GALAR_CUP_")}==14,"Cup cohort not retained")
species=Marshal.load(pin(File.join(stock,"Data/species.dat"),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",true))
yr=JSON.parse(File.binread(File.join(yell,"receipt.json"),50000))
need(yr.values_at("schema","stock_unchanged","mounted","native","installer")==["mapid-galar-g04-route6-trainers-scratch-v1",true,false,false,false],"wrong Route 6 trainer cohort")
local=%w[trainers.dat trainer_types.dat].to_h do |n|
  [n,Marshal.load(pin(File.join(yell,n),yr.fetch("catalogs").fetch(n).fetch("sha256")))]
end
yell_type=:BLUE_GALAR_ROUTE6_YELL
types={yell_type=>local["trainer_types.dat"].fetch(yell_type)}
parties={}; lane={}
BlueGalarRoute6Story::TEAMS.each do |tag,team|
  key=[yell_type,"Recruta Rota 6",tag==:yell_one ? 0 : 1]
  y=local["trainers.dat"].fetch(key)
  need(yr.fetch("keys").fetch(tag.to_s)==[key[0].to_s,*key[1,2]]&&
       y.pokemon.map{|m|m.values_at(:species,:form,:level,:gender)}==team,"native trainer disobeys signed Route 6 team")
  parties[key]=y
  lane[tag]={trainer:key,map:7016,actor:tag==:yell_one ? 7551 : 7552}
end
variants={}
{ sword:[:BLUE_GALAR_STOW_BEA,"Bea",1], shield:[:BLUE_GALAR_STOW_ALLISTER,"Allister",0] }.each do |edition,(type,name,gender)|
  team=BlueGalarStowArenaCast::PARTY.fetch(edition)
  need(team.size==4&&team.last.first==BlueGalarStowArenaCast::ACE.fetch(edition),"invalid original Stow roster")
  mons=team.map do |sp,form,level|
    candidate=species[form==0 ? sp : ("%s_%d"%[sp,form]).to_sym]
    need(candidate&&candidate.instance_variable_get(:@form)==form&&level.between?(34,36),"missing Stow species/form")
    {species:sp,level:level}.merge(form==0 ? {} : {form:form})
  end
  key=[type,name,0]
  types[type]=GameData::TrainerType.new(id:type,real_name:"Líder de Ginásio",gender:gender,
    base_money:160,pbs_file_suffix:"galar_stow_edition_leaders")
  parties[key]=GameData::Trainer.new(id:key,trainer_type:type,real_name:name,version:0,items:[],
    pokemon:mons,real_lose_text:"Boa batalha!",pbs_file_suffix:"galar_stow_edition_leaders")
  variants[edition]={trainer:key,party:team,map:nil,actor:BlueGalarStowArenaCast::ACTOR,ace:team.last.first}
end
Dir.mkdir(out)
catalog={"trainer_types.dat"=>types,"trainers.dat"=>parties}.to_h do |n,insertions|
  before=base.fetch(n)
  need((before.keys&insertions.keys).empty?,"trainer identifiers would overwrite signed old content")
  blob=Marshal.dump(before.merge(insertions)); back=Marshal.load(blob)
  need(back.size==before.size+insertions.size&&(before.merge(insertions)).all?{|k,v|Marshal.dump(v)==Marshal.dump(back.fetch(k))},"changed an existing party")
  File.binwrite(File.join(out,n),blob)
  [n,{before:w.fetch("files").fetch("Data/"+n),after:sha(blob),added:insertions.size}]
end
habitat=[:sword,:shield].to_h do |ed|
  rows=[:hidden,:visible].to_h do |method|
    h=BlueGalarRoute6Story.land(ed,method)
    need(h[:rows].sum{|a|a.last}==100&&h[:rows].all?{|sp,form,weight|species.key?(form.zero? ? sp : ("%s_%d"%[sp,form]).to_sym)&&weight>0},"invalid edition-specific Route 6 roster")
    [method,h]
  end
  [ed,rows]
end
File.write(File.join(out,"receipt.json"),JSON.generate({prior:sha(raw),catalog:catalog,
  first_three_preserved:3,cup_parties_preserved:14,route6:lane,stow:variants,route6_habitat:habitat,
  active_battles:0,active_encounters:0,active_transfers:0,native:false,installer:false,launch_permitted:false})+"\n")
puts "MAPID_GALAR_G04_FOUR_AUTHENTIC_OPPONENTS_TYPED_OK route6=2 stow=2 prior_gym=3 cup=14 native=false"
