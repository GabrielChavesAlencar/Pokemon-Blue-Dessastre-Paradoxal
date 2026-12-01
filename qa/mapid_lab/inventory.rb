# frozen_string_literal: true
# MapInfos from the pinned public donor only, not from a user profile.
module RPG
  class MapInfo; end
end
input, output = ARGV
abort "usage: inventory.rb donor-mapinfos output" unless input && output
bytes = File.binread(input)
abort "invalid Marshal input size" unless bytes.bytesize.between?(10, 1_000_000)
data = Marshal.load(bytes)
abort "not a MapInfos hash" unless data.is_a?(Hash)
rows = data.map do |id, map|
  abort "invalid map entry" unless id.is_a?(Integer) && id.between?(1, 10_000) && map.instance_of?(RPG::MapInfo)
  parent = map.instance_variable_get(:@parent_id)
  abort "invalid parent for #{id}" unless parent.is_a?(Integer) && (parent.zero? || (parent != id && data.key?(parent)))
  [id, parent]
end
File.write(output, rows.sort.map { |id, parent| "#{id},#{parent}\n" }.join)
