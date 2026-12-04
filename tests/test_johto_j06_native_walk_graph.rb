require ARGV.fetch(0)
g = BlueJohtoJ06WalkGraph
raise "reciprocal route failed" unless g.trace(65,61,[8,8],[[8,12]]) { |*| true }[:path].map(&:first) == [2,2,2,2]
negative = g.trace(65,61,[0,0],[[0,60]]) do |p,d|
  # Downward reports alone cannot prove upward traversal.
  d != 8 && p[1] != 9
end
raise "irreversible tile traversed" unless negative[:goal].nil? && negative[:visited] == 65
bounded = g.trace(65,61,[0,0],[[64,60]]) { |*| true }
raise "native coordinate overflow" unless bounded[:visited] == 3965 && bounded[:path].size == 124
begin
  g.trace(65,61,[0,0],[[65,60]]) { |*| true }
  raise "out-of-map target passed"
rescue RuntimeError => e
  raise unless e.message == "out of native terrain"
end
puts "JOHTO_J06_BOUNDED_NATIVE_WALK_GRAPH_FIXTURE_OK cells_limit=3965 native=0"
