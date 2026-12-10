require_relative "MapIDAndroidGraphicsEntryProbe"

class Bitmap
  def self.max_size; 16_384; end
  attr_reader :width, :height
  def initialize(width, height, mega)
    @width, @height, @mega = width, height, mega
  end
  def mega?; @mega; end
end

class TilemapRenderer
  class TilesetBitmaps
    def initialize
      @bitmaps, @bitmap_wraps, @load_counts = {}, {}, {}
    end
    def add(name, bitmap, wrap)
      @bitmaps[name] = bitmap
      @bitmap_wraps[name] = wrap
      @load_counts[name] = 1
    end
    def set_src_rect; end
  end
  module TilesetWrapper
    MAX_TEX_SIZE = 16_384
  end
  attr_reader :tilesets
  def initialize; @tilesets = TilesetBitmaps.new; end
end

Map = Struct.new(:map_id, :tileset_id, :tileset_name)
class Scene
  attr_reader :map_renderer, :calls
  def initialize
    @map_renderer = TilemapRenderer.new
    @calls = 0
  end
  def createSpritesets(map, dims:, wrap:)
    @calls += 1
    $game_map = map
    map_renderer.tilesets.add(map.tileset_name, Bitmap.new(*dims, false), wrap)
    yield :sprite_return
  end
end
module Agent
  def self.perform(map, dims:, wrap:, fail: false)
    $scene.createSpritesets(map, dims: dims, wrap: wrap) { :sprite_return }
    raise "original transfer failure" if fail
    true
  end
end

pallet = Map.new(276, 28, "FRLG_Preview_Outside")
hoenn = Map.new(2000, 48, "BlueLab_hoenn_RSE_Outside")
decades = Map.new(9077, 25, "Outside")
$scene = Scene.new
raise "observer installed by requiring" unless Scene.ancestors.first == Scene
raise "unobservable stack accepted" if MapIDAndroidGraphicsEntryProbe.install(Object, Agent, -> (_) {})
lines = []
sink = -> (line) { lines << line; raise "log sink unavailable" }
raise "observer failed to install" unless MapIDAndroidGraphicsEntryProbe.install(Scene, Agent, sink)
raise "observer installed twice" if MapIDAndroidGraphicsEntryProbe.install(Scene, Agent, sink)
if ARGV == ["cold"]
  [[pallet, [256, 16064], false], [hoenn, [512, 16384], true],
   [decades, [768, 16384], true]].each do |map, dims, wrap|
    $scene.createSpritesets(map, dims: dims, wrap: wrap) { :new_game_fixture }
  end
  raise "not comparable across trial paths" unless lines.map { |row| row.split("\t").values_at(1, 3) } ==
    [["no_agent_seen", "276"], ["no_agent_seen", "2000"], ["no_agent_seen", "9077"]]
  puts "MAPID_ANDROID_GRAPHICS_ENTRY_COLD_FIXTURE_OK samples=3 native=0"
  exit
end
r = $scene.createSpritesets(pallet, dims: [256, 16064], wrap: false) { |native| native }
raise "changed native scene return" unless r == :sprite_return
$scene.createSpritesets(pallet, dims: [256, 16064], wrap: false) { :repeat }
begin
  Agent.perform(decades, dims: [768, 16384], wrap: true, fail: true)
  raise "swallowed original exception"
rescue RuntimeError => e
  raise unless e.message == "original transfer failure"
end
raise "changed agent boolean" unless Agent.perform(hoenn, dims: [512, 16384], wrap: true) == true
raise "agent signal not distinguishable" unless Agent.perform(decades, dims: [768, 16384], wrap: true) == true
$scene.createSpritesets(hoenn, dims: [512, 16384], wrap: true) { :prev }
$scene.createSpritesets(Map.new(9077, 500, "other"), dims: [256, 65536], wrap: false) { :mismatch }
raise "scene call executed extra times" unless $scene.calls == 7
summary = lines.map { |r| r.split("\t") }
raise "wrong sample classes" unless summary.map { |r| [r[1], r[3]] } ==
  [["no_agent_seen", "276"], ["after_agent", "2000"], ["after_agent", "9077"], ["post_agent_walk", "2000"]]
raise "wrong runtime wrap data" unless summary[1].values_at(7, 8, 9, 10, 13, 15, 16) ==
  ["512", "16384", "16384", "16384", "yes", "yes", "yes"]
raise "wrong three atlas records" unless summary[2][2] == "Outside" && summary[2][7] == "768"
raise "leaked unexpected data" unless lines.all? { |line| line.ascii_only? && line.bytesize < 250 }
puts "MAPID_ANDROID_GRAPHICS_ENTRY_PROBE_FIXTURE_OK samples=4 exact_maps=3 save_access=0 native=0"
