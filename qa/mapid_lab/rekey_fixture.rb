# frozen_string_literal: true
# W04 offline serializer: use only authored Lab fixtures, never personal saves
# or externally supplied Marshal payloads.
module RPG
  class Map; end
  class MapInfo; end
  class Event
    class Page
      class Condition; end
      class Graphic; end
    end
  end
  class EventCommand; end
  class MoveRoute; end
  class MoveCommand; end
end
class Table
  def self._load(raw)
    obj = allocate
    obj.instance_variable_set(:@raw, raw)
    obj
  end
  def _dump(_); @raw; end
end
def need(ok,msg); raise msg unless ok; end

src, dst, mapping = ARGV
need(src && dst && mapping && !File.exist?(dst), "usage: rekey_fixture old new id-plan")
def map_path(data, id)
  need(id.is_a?(Integer) && id.between?(1,10_000),"bad fixture id")
  File.join(data, format("Map%03d.rxdata",id))
end
src_data = File.join(src,"Data")
pairs = File.readlines(mapping, chomp: true).map do |line|
  need(line.match?(/\A[1-9][0-9]{0,4},[1-9][0-9]{0,3}\z/), "invalid wire mapping")
  line.split(",").map(&:to_i)
end
lookup = pairs.to_h
info = Marshal.load(File.binread(File.join(src_data,"MapInfos.rxdata")))
need(lookup.keys.sort == info.keys.sort && lookup.size == pairs.size &&
     lookup.values.uniq.size == pairs.size, "unmapped or duplicate ID")
maps = {}
new_info = {}
info.each do |previous, meta|
  target = lookup.fetch(previous)
  parent = meta.instance_variable_get(:@parent_id)
  meta.instance_variable_set(:@parent_id,parent.zero? ? 0 : lookup.fetch(parent))
  new_info[target] = meta
  map = Marshal.load(File.binread(map_path(src_data,previous)))
  map.instance_variable_get(:@events).each_value do |event|
    event.instance_variable_get(:@pages).each do |page|
      page.instance_variable_get(:@list).each do |cmd|
        code = cmd.instance_variable_get(:@code)
        need([0,123,201].include?(code),"fixture uses unreviewed command #{code}")
        next unless code == 201
        args = cmd.instance_variable_get(:@parameters)
        need(args.size == 6 && args[0] == 0 && args.all? { |n| n.is_a?(Integer) },
             "computed destination cannot be remapped")
        args[1] = lookup.fetch(args[1])
      end
    end
  end
  maps[target] = map
end
Dir.mkdir(dst)
data = File.join(dst, "Data")
Dir.mkdir(data)
File.binwrite(File.join(data,"MapInfos.rxdata"),Marshal.dump(new_info))
maps.each { |id, map| File.binwrite(map_path(data,id),Marshal.dump(map)) }
