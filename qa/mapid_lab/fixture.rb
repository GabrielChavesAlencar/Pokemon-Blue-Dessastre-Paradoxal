# frozen_string_literal: true
# Clean-room RGSS fixture, no graphics, game binaries, official maps or save data.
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
  def initialize(width, height, layers)
    @shape = [3, width, height, layers, width * height * layers]
    @cells = [384] * (width * height) + [0] * (width * height * (layers - 1))
  end
  def _dump(_depth)
    @shape.pack("V5") + @cells.pack("v*")
  end
  def self._load(bytes)
    dim, w, h, z, count = bytes.unpack("V5")
    abort "invalid Table" unless dim == 3 && w * h * z == count && bytes.bytesize == 20 + count * 2
    o = allocate
    o.instance_variable_set(:@shape, [dim, w, h, z, count])
    o.instance_variable_set(:@cells, bytes.byteslice(20..-1).unpack("v*"))
    o
  end
end
IDS = [999, 1000, 1001, 5000, 9000, 9999, 10000].freeze

def obj(type, **values)
  out = type.allocate
  values.each { |key, value| out.instance_variable_set("@#{key}", value) }
  out
end

def command(code, *parameters)
  obj(RPG::EventCommand, code: code, indent: 0, parameters: parameters)
end

def event(id, x, y, commands, name)
  # Ordinary action-button events. Later native QA binds real graphics/terrain.
  condition = obj(RPG::Event::Page::Condition, switch1_valid: false, switch2_valid: false,
                  variable_valid: false, self_switch_valid: false, switch1_id: 1,
                  switch2_id: 1, variable_id: 1, variable_value: 0, self_switch_ch: "A")
  graphic = obj(RPG::Event::Page::Graphic, tile_id: 0, character_name: "",
                character_hue: 0, direction: 2, pattern: 0, opacity: 255, blend_type: 0)
  route = obj(RPG::MoveRoute, repeat: true, skippable: false,
              list: [obj(RPG::MoveCommand, code: 0, parameters: [])])
  page = obj(RPG::Event::Page, condition: condition, graphic: graphic, move_type: 0,
             move_speed: 3, move_frequency: 3, move_route: route,
             walk_anime: true, step_anime: false, direction_fix: true, through: false,
             always_on_top: false, trigger: 0, list: commands + [command(0)])
  obj(RPG::Event, id: id, name: name, x: x, y: y, pages: [page])
end

def map_name(id)
  abort "invalid fixture ID" unless id.is_a?(Integer) && id.between?(1, 10_000)
  format("Map%03d.rxdata", id)
end

root = ARGV.fetch(0)
abort "fixture output already exists" if File.exist?(root)
Dir.mkdir(root)
data = File.join(root, "Data")
Dir.mkdir(data)
infos = {}
IDS.each_with_index do |id, i|
  infos[id] = obj(RPG::MapInfo, name: "Lab #{id}", parent_id: i.zero? ? 0 : IDS.first,
                  order: i + 1, expanded: false, scroll_x: 0, scroll_y: 0)
  events = {
    3 => event(3, 5, 5, [command(123, "A", 0)], "Lab self-switch")
  }
  events[1] = event(1, 12, 6, [command(201, 0, IDS[i+1], 3, 6, 6, 0)], "Lab next") if i + 1 < IDS.size
  events[2] = event(2, 2, 6, [command(201, 0, IDS[i-1], 11, 6, 4, 0)], "Lab return") if i.positive?
  map = obj(RPG::Map, tileset_id: 1, width: 16, height: 12,
            autoplay_bgm: false, autoplay_bgs: false, encounter_list: [], encounter_step: 30,
            data: Table.new(16, 12, 3), events: events)
  File.binwrite(File.join(data, map_name(id)), Marshal.dump(map))
end
File.binwrite(File.join(data, "MapInfos.rxdata"), Marshal.dump(infos))
