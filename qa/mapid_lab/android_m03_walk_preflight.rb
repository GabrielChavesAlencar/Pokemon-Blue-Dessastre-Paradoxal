# frozen_string_literal: true
# Reads only the seven synthetic maps produced by the preceding hosted QA step.
module RPG
  class Map; end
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
    raise "unexpected synthetic floor" unless raw.unpack("V5") == [3, 16, 12, 3, 576] &&
      raw.bytesize == 1172 && raw.byteslice(20..-1).unpack("v*") == [384] * 192 + [0] * 384
    new
  end
end
IDS = [999, 1000, 1001, 5000, 9000, 9999, 10000].freeze
def at(obj, *names)
  names.map { |name| obj.instance_variable_get("@#{name}") }
end
def check(condition)
  raise "unexpected fixture path" unless condition
end
def action(events, id, x, y, command)
  event = events.fetch(id)
  n, ex, ey, pages = at(event, :id, :x, :y, :pages)
  check([n, ex, ey] == [id, x, y] && pages.size == 1)
  trigger, condition, through, list = at(pages.first, :trigger, :condition, :through, :list)
  check(trigger == 0 && through == false &&
    at(condition, :switch1_valid, :switch2_valid, :variable_valid, :self_switch_valid) == [false] * 4)
  check(list.map { |row| at(row, :code, :indent, :parameters) } == [command, [0, 0, []]])
end
check(ENV["GITHUB_ACTIONS"] == "true" && ENV["RUNNER_OS"] == "Linux" &&
  ENV["GITHUB_REPOSITORY"] == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" &&
  ENV["GITHUB_REF"] == "refs/heads/qa/mapid-m03-joiplay-pilot-source")
stage = File.join(File.realpath(ENV.fetch("RUNNER_TEMP")), "blue-m03-stage")
root = ARGV.fetch(0)
check(["blue-mapid-m03-overlay-runtime", "blue-mapid-m03-overlay-python"].any? do |name|
  root == File.join(stage, name) && File.realpath(root) == root
end)
maps = IDS.map do |id|
  path = File.join(root, "Data", format("Map%03d.rxdata", id))
  check(File.realpath(path) == path && File.size(path) <= 8192)
  data = Marshal.load(File.binread(path))
  tileset, width, height, events = at(data, :tileset_id, :width, :height, :events)
  check([tileset, width, height] == [27, 16, 12])
  events
end
maps.each_with_index do |events, i|
  check(events.keys.sort == ([3] + (i < 6 ? [1] : []) + (i.positive? ? [2] : [])).sort)
  action(events, 1, 12, 6, [201, 0, [0, IDS[i + 1], 3, 6, 6, 0]]) if i < 6
  action(events, 2, 2, 6, [201, 0, [0, IDS[i - 1], 11, 6, 4, 0]]) if i.positive?
  action(events, 3, 5, 5, [123, 0, ["A", 0]])
end
begin
  action(maps.last, 3, 6, 5, [123, 0, ["A", 0]])
rescue RuntimeError => e
  raise unless e.message == "unexpected fixture path"
else
  raise "wrong interaction tile accepted"
end
puts "MAPID_M03_WALK_PREFLIGHT_OK forward=6 return=6 start=999,10,6 save_tile=10000,5,6 switch=3A native=false"
