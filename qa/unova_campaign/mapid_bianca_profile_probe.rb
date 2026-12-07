# Run the five real RegionTravel method bodies against controlled engine substitutes.
require "json"
work = File.expand_path(ARGV.fetch(0))
fixture = JSON.parse(File.binread(File.join(work,"keys.json")))
Name = Struct.new(:name)
MapFile = Struct.new(:width,:height,:events)
Event = Struct.new(:pages)
Page = Struct.new(:list)
Command = Struct.new(:code,:parameters)
Meta = Struct.new(:outdoor_map,:real_name)
module GameData
  module MapMetadata
    DATA = {4002=>Meta.new(true,"Nuvema Town")}
  end
end
class Game_Map
  attr_reader :map_id
  def setup(id)
    @map_id=id
  end
  def valid?(_x,_y) = true
  def passable?(_x,_y,_direction) = true
  def events = {}
end
module BlueMapIDHoennPhysicalRelease
  def self.ready? = true
end
$names = fixture.fetch("name")
$sizes = fixture.fetch("sizes")
$exists = true
$kalos_edges = fixture.fetch("kalos_edges")
def stock_index(ids)
  ids.to_h { |id| [id, Name.new($names[id.to_s] || "Other map")] }
end
def load_data(path)
  return $index if path=="Data/MapInfos.rxdata"
  id = path[/\AMap(\d+)\.rxdata\z/,1] || path[/\AData\/Map(\d+)\.rxdata\z/,1]
  raise "unscoped fixture path: #{path}" unless $sizes.key?(id)
  e = id=="5000" ? {1=>Event.new([Page.new($kalos_edges.map { |raw| Command.new(201,raw) })])} : {}
  MapFile.new(*$sizes[id],e)
end
def pbRgssExists?(path) = $exists && $sizes.key?(path[/\AData\/Map(\d+)\.rxdata\z/,1])

load File.join(work,"travel.rb")
BlueRegionTravel.define_singleton_method(:installed?) { true }
BlueRegionTravel.const_set(:LAB_LITTLEROOT_NAME,$names.fetch("2000"))
BlueRegionTravel.const_set(:LAB_LITTLEROOT_SIZE,$sizes.fetch("2000"))
BlueRegionTravel.const_set(:LAB_TWINLEAF_NAME,$names.fetch("3002"))
BlueRegionTravel.const_set(:LAB_TWINLEAF_SIZE,$sizes.fetch("3002"))
BlueRegionTravel.const_set(:LAB_NUVEMA_NAME,$names.fetch("4002"))
BlueRegionTravel.const_set(:LAB_VANIVILLE_NAME,$names.fetch("5002"))
sites = {
  lab_johto_points:1002, lab_hoenn_points:2000, sinnoh_points:3002, unova_points:4002, kalos_points:5002
}
spawns = {"JOHTO"=>[1002,13,34,2],"HOENN"=>[2004,25,6,2],"SINNOH"=>[3000,9,8,2]}
def assert(value,msg)
  raise msg unless value
end
def reject_sites(sites)
  assert(sites.keys.all? { |m| BlueRegionTravel.public_send(m).nil? },"one regional gate accepted a wrong world")
end
load File.join(work,"old.rb")
$index=stock_index(fixture.fetch("old"))
sites.each { |m,id| assert(BlueRegionTravel.public_send(m)&.first&.first==id,"old gate #{m} not exercised") }
spawns.each { |r,point| assert(BlueMapIDRegionalPrologue.verified_spawn(r)==point,"old starter #{r} not exercised") }
$index=stock_index(fixture.fetch("now"))
reject_sites(sites)
Object.send(:remove_const,:BlueMapIDRegionalPrologue)
load File.join(work,"new.rb")
sites.each { |m,id| assert(BlueRegionTravel.public_send(m)&.first&.first==id,"new gate #{m} rejected exact ledger") }
spawns.each { |r,point| assert(BlueMapIDRegionalPrologue.verified_spawn(r)==point,"starter #{r} drifted") }
["KANTO","DECADES","UNOVA"].each { |r| assert(BlueMapIDRegionalPrologue.verified_spawn(r).nil?,"unexpected starter #{r}") }
BlueMapIDHoennPhysicalRelease.define_singleton_method(:ready?) { false }
assert(BlueMapIDRegionalPrologue.verified_spawn("HOENN").nil?,"Hoenn existing release gate lost")
$exists=false
reject_sites(sites)
$exists=true
$index.fetch(4002).name="Nuvema in another slot"
assert(BlueRegionTravel.unova_points.nil?,"Nuvema name guard lost")
$index.fetch(4002).name=BlueRegionTravel.const_get(:LAB_NUVEMA_NAME)
old_metadata=GameData::MapMetadata::DATA.fetch(4002)
GameData::MapMetadata::DATA[4002]=Meta.new(false,"Nuvema Town")
assert(BlueRegionTravel.unova_points.nil?,"Nuvema metadata guard lost")
GameData::MapMetadata::DATA[4002]=old_metadata
now,old,wrong=fixture.values_at("now","old","wrong")
[old,wrong,now.reject { |id| id==1074 }+[1074.0],
 now.reject { |id| id==4000 }+[4047], now.reject { |id| id==4078 }+["4078"]].each do |ids|
  $index=stock_index(ids)
  reject_sites(sites)
  assert(spawns.keys.all? { |r| BlueMapIDRegionalPrologue.verified_spawn(r).nil? },"wrong world can start")
end
puts "UNOVA_EXACT_WORLD_RUBY_PROBE_OK travel_sites=5 prior_spawns=3 stale_foreign_worlds=5 native=false"
