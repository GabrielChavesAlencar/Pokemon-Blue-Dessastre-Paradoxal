# Pure, bounded graph over engine-reported reciprocal movement; no movement state is forged.
module BlueJohtoJ06WalkGraph
  DIR = {2=>[0,1,8],4=>[-1,0,6],6=>[1,0,4],8=>[0,-1,2]}.freeze

  def self.trace(width, height, start, goals)
    raise "unexpected Johto R30 native dimensions" unless width == 65 && height == 61
    raise "unbounded native targets" unless start.is_a?(Array) && goals.is_a?(Array) && (1..5).cover?(goals.size)
    inside = ->(xy) { xy.is_a?(Array) && xy.size == 2 && xy.all? { |n| n.instance_of?(Integer) } &&
                              (0...width).cover?(xy[0]) && (0...height).cover?(xy[1]) }
    raise "out of native terrain" unless inside.call(start) && goals.all? { |xy| inside.call(xy) }
    chain = {start=>nil}
    queue = [start]
    index = 0
    while index < queue.size
      point = queue[index]
      index += 1
      if goals.include?(point)
        path = []
        prev = point
        while chain[prev]
          prior, direction = chain[prev]
          path << [direction, prev]
          prev = prior
        end
        return {visited: chain.size, goal: point, path: path.reverse}
      end
      DIR.each do |direction, (dx, dy, back)|
        step = [point[0] + dx, point[1] + dy]
        next if chain.key?(step) || !inside.call(step)
        next unless yield(point, direction) && yield(step, back)
        chain[step] = [point, direction]
        queue << step
      end
    end
    {visited: chain.size, goal: nil, path: []}
  end
end
