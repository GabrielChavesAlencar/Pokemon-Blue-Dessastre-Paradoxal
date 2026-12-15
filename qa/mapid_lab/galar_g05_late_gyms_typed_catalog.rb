# Scope: detached main-gym trainer records and reusable TM definitions.
require "digest"
require "json"
require_relative "../../scripts/regions/GalarLateGymStory"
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
{"006_Item.rb"=>"94ac69921fb4a3c22c730d5155d3a559a3d6afb5",
 "014_TrainerType.rb"=>"ec3ac2a158ca924543033775f236e99f31b216ab",
 "015_Trainer.rb"=>"7c50a1f353ce87be5b3c83c0b9e4320c6ada6582"}.each do |name,h|
  bytes=pin(File.join(engine,"Data/Scripts/010_Data/002_PBS data",name),h,true)
  eval(bytes,TOPLEVEL_BINDING,name,1)
end
raw=File.binread(File.join(world,"receipt.json"),262145)
need(raw.bytesize.between?(1,262144),"wrong source manifest size")
w=JSON.parse(raw)
need(w.values_at("maps","cup_story_roles","cup_story_parties","native","installer","launch_permitted","active_bindings")==[46,10,14,false,false,false,false],
     "wrong source 46-map world")
base=%w[trainer_types.dat trainers.dat items.dat].to_h do |p|
  [p,Marshal.load(pin(File.join(world,"Data",p),w.fetch("files").fetch("Data/"+p)))]
end
species=Marshal.load(pin(File.join(stock,"Data/species.dat"),"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d",true))
moves=Marshal.load(pin(File.join(stock,"Data/moves.dat"),"698261511dcc72b5403c39da2e9bea0d57d58ebc",true))
mart=base.fetch("items.dat").fetch(:TM79)
need(mart.pocket>0,"unverified TM bag pocket")
g=BlueGalarLateGymStory
rules={gordie:[:ROCKTOMB,48,:sword],melony:[:ICYWIND,27,:shield],piers:[:SNARL,85,:both],raihan:[:BREAKINGSWIPE,99,:both]}
need(g::TRACK.keys.sort==rules.keys.sort&&g::TEAMS.keys.sort==rules.keys.sort,"wrong late leader scope")
typed,teams,items={},{},{}
roles={}
rules.each do |gym,(move,number,edition)|
  typ,name,version,badge,item=g::TRACK.fetch(gym)
  team=g::TEAMS.fetch(gym)
  need(team.size==4&&version==0&&moves.key?(move),"outside exact main-gym catalog")
  raw_party=team.map do |sp,lvl,form|
    need(species.key?(sp)&&lvl.between?(40,48)&&
       (form==0||(gym==:melony&&sp==:DARMANITAN&&form==2&&species.values.any?{|r|r.instance_variable_get(:@species)==sp&&r.instance_variable_get(:@form)==form})),
       "missing or wrong late Gym source species/form")
    {species:sp,level:lvl}.merge(form==0 ? {} : {form:form})
  end
  typed[typ]=GameData::TrainerType.new(id:typ,real_name:"Líder de Ginásio",gender:gym==:melony ? 1 : 0,
    base_money:160,pbs_file_suffix:"galar_late_gyms")
  key=[typ,name,version]
  teams[key]=GameData::Trainer.new(id:key,trainer_type:typ,real_name:name,version:version,items:[],pokemon:raw_party,
    real_lose_text:"Boa batalha!",pbs_file_suffix:"galar_late_gyms")
  label="MT#{number} de Galar"
  items[item]=GameData::Item.new(id:item,real_name:label,real_name_plural:label,pocket:mart.pocket,price:0,
    field_use:3,move:move,consumable:false,real_description:"MT reutilizável do Ginásio de Galar.",pbs_file_suffix:"galar_late_gym_rewards")
  roles[gym]={party:team,edition:edition,badge_must_be_awarded_by_stock:badge,tm:item,move:move}
end
need(base["trainers.dat"].keys.count{|a|a.is_a?(Array)&&a[0].to_s.start_with?("BLUE_GALAR_CUP_")}==14,
     "the previous Cup party cohort was lost")
Dir.mkdir(out)
compiled={"trainer_types.dat"=>typed,"trainers.dat"=>teams,"items.dat"=>items}.to_h do |n,rows|
  original=base.fetch(n)
  need(rows.size==4&&(original.keys&rows.keys).empty?,"would overwrite a stock or campaign entry")
  blob=Marshal.dump(original.merge(rows)); back=Marshal.load(blob)
  need(back.size==original.size+4&&original.all?{|k,v|Marshal.dump(v)==Marshal.dump(back.fetch(k))},
       "an existing stock entry was changed")
  if n=="trainers.dat"
    melony=back.fetch([:BLUE_GALAR_MELONY,"Melony",0])
    need(melony.pokemon[1].values_at(:species,:level,:form)==[:DARMANITAN,40,2],
         "Melony lost Galarian Darmanitan's exact form")
  elsif n=="items.dat"
    roles.each_value do |proof|
      item=back.fetch(proof[:tm])
      need(item.field_use==3&&item.move==proof[:move]&&!item.consumable&&item.pocket==mart.pocket,
          "late gym TM changed bag semantics")
    end
  end
  File.binwrite(File.join(out,n),blob)
  [n,{before:w.fetch("files").fetch("Data/"+n),after:sha(blob),appended:rows.size}]
end
File.write(File.join(out,"receipt.json"),JSON.generate({predecessor_sha256:sha(raw),catalog:compiled,roles:roles,
  piers_no_dynamax_requires_host:true,raihan_doubles_requires_host:true,active_battles:0,awarded_items:0,
  native:false,installer:false,launch_permitted:false})+"\n")
puts "MAPID_GALAR_G05_FOUR_LATE_LEADERS_TYPED_SOURCE_OK teams=4 reusable_machines=4 cup_parties_preserved=14 awards=0 native=false"
