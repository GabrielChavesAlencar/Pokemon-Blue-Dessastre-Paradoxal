# Scope: detached original Route 8 pickups and version-correct reusable machines.
require "digest"
require "json"
require_relative "../../scripts/regions/GalarRoute8Items"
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
item_code="006_Item.rb"
eval(pin(File.join(engine,"Data/Scripts/010_Data/002_PBS data",item_code),
 "94ac69921fb4a3c22c730d5155d3a559a3d6afb5",true),TOPLEVEL_BINDING,item_code,1)
raw=File.binread(File.join(world,"receipt.json"),262145)
need(raw.bytesize.between?(1,262144),"invalid input receipt")
w=JSON.parse(raw)
m=BlueGalarRoute8Items
need(w["maps"]==60&&w["route8_signed_grass_cells"]==110&&w["route8_source_habitat_patches"]==6&&
     w["route8_typed_trainers"]==6&&w["route8_sealed_hidden_pools"]==3&&w["route8_trainer_placements"]==0&&
     w["route8_active_battles"]==0&&w["route8_step_chance"].nil?&&
     w.values_at("native","installer","launch_permitted","active_bindings","route8_encounters_mounted")==[false,false,false,false,false],
     "expected integrated detached Route 8 world and item registry only")
item_file="Data/items.dat";item_hash=w.fetch("files").fetch(item_file)
items=Marshal.load(pin(File.join(world,item_file),item_hash))
moves=Marshal.load(pin(File.join(stock,"Data/moves.dat"),"698261511dcc72b5403c39da2e9bea0d57d58ebc",true))
tm_pocket=items.fetch(:TM79).pocket
need(tm_pocket.is_a?(Integer)&&tm_pocket.positive?,"unverified stock TM pocket")
added=m::MACHINES.to_h do |id,(number,move,old_id,old_move)|
  existing=items.fetch(old_id)
  need(existing.move==old_move&&move!=old_move&&moves.key?(move)&&!items.key?(id),"global TM collision or missing original move")
  label="MT#{number} de Galar"
  [id,GameData::Item.new(id:id,real_name:label,real_name_plural:label,pocket:tm_pocket,price:0,
    field_use:3,move:move,consumable:false,real_description:"MT reutilizável da Rota 8 de Galar.",
    pbs_file_suffix:"galar_route08_original_items")]
end
proof=m::PICKUPS.to_h do |key,(zone,method,id,count,landmark)|
  value=m.lookup(map:7018,zone:zone,approach:method,key:key)
  need([:scrub,:frost].include?(zone)&&[:visible,:hidden].include?(method)&&[1,2,3].include?(count)&&
    (items.key?(id)||added.key?(id))&&value.values_at(:inventory_key,:quantity,:landmark,:position,:active)==[id,count,landmark,nil,false]&&
    !m.lookup(map:7017,zone:zone,approach:method,key:key)&&
    !m.lookup(map:7018,zone:zone,approach:method==:visible ? :hidden : :visible,key:key)&&
    !m.lookup(map:7018,zone:zone==:scrub ? :frost : :scrub,approach:method,key:key),"unsafe Route 8 reward")
  [key,value.merge(zone:zone,discovery:method)]
end
need(proof.size==14&&proof.values.count{|v|v[:discovery]==:hidden}==6&&
  proof.values.count{|v|v[:zone]==:scrub}==13&&proof.values.sum{|v|v[:quantity]}==21&&
  proof.fetch(:west_snow_grass).values_at(:zone,:quantity,:discovery)==[:frost,2,:hidden],
  "wrong retail discovery grouping or quantity")
out_bytes=Marshal.dump(items.merge(added));after=Marshal.load(out_bytes)
need(after.size==items.size+2&&items.all?{|k,v|Marshal.dump(v)==Marshal.dump(after.fetch(k))},
     "original registry was overwritten")
m::MACHINES.each do |k,(_,move,old_id,old_move)|
  q=after.fetch(k)
  need(q.field_use==3&&q.move==move&&!q.consumable&&q.pocket==tm_pocket&&after.fetch(old_id).move==old_move,
       "regional and stock TM data cross-contaminated")
end
Dir.mkdir(out);Dir.mkdir(File.join(out,"Data"))
File.binwrite(File.join(out,item_file),out_bytes)
File.write(File.join(out,"receipt.json"),JSON.generate({
  predecessor:sha(raw),map:7018,pickups:proof,machines:m::MACHINES,catalog:{before:item_hash,after:sha(out_bytes),appended:2},
  route8_map_sha256:w.fetch("files").fetch("Data/Map7018.rxdata"),verified_world_maps:60,
  native:false,installer:false,launch_permitted:false,physical_placements:0,awarded_items:0
})+"\n")
puts "MAPID_GALAR_G05_ROUTE8_ORIGINAL_PICKUPS_TYPED_SOURCE_OK pickups=14 hidden=6 visible=8 total_items=21 reusable_tms=2 placements=0 granted=0 verified_maps=60 native=false"
