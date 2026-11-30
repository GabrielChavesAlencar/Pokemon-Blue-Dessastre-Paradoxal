# Isolated Ruby contract; does not run Game.exe, modify maps, or use saves.
require "tmpdir"
require "fileutils"

module RPG
  EventCommand = Struct.new(:code, :indent, :parameters)
  class Event
    attr_accessor :id, :name, :x, :y, :pages
    def initialize(x, y)
      @x, @y = x, y
      graphic = Struct.new(:character_name, :direction).new
      @pages = [Struct.new(:trigger, :through, :direction_fix, :graphic, :list).new(nil,nil,nil,graphic)]
    end
  end
end
Game_Event = Struct.new(:map_id, :raw, :map) do
  def x; raw.x; end
  def y; raw.y; end
  def id; raw.id; end
  def name; raw.name; end
  def trigger; raw.pages[0].trigger; end
  def at_coordinate?(x2, y2); x2 == x && y2 == y; end
  def jumping?; false; end
  def start; @starts = starts + 1; end
  def starts; @starts || 0; end
  def starting; starts > 0; end
end
class Game_Player < Struct.new(:x, :y, :direction, :native_touch)
  def check_event_trigger_touch(dir); native_touch; end
end
class Game_Map
  attr_reader :map_id, :events, :width, :height
  def setup(id)
    @map_id, @events = id, {}
    @width, @height = 56, 46
    :native_setup
  end
  def valid?(x, y); x >= 0 && x < width && y >= 0 && y < height; end
end
class Scene_Map
  def createSpritesets; :native_scene; end
  def createSingleSpriteset(index); :native_single; end
end
class PokemonMapFactory
  attr_accessor :maps, :destination
  def isPassableFromEdge?(x, y); true; end
  def getNewMap(x, y, from); [destination, x, y] if destination; end
end
module BlueKantoPilot
  class << self
    attr_accessor :active, :scope, :local
  end
  def self.kanto_current?; active; end
  def self.kanto_map_id(source); scope[source]; end
  def self.progress; local; end
  def self.t(en, pt); pt; end
end
Bag = Struct.new(:tea) do
  def has?(item); item == :TEA && tea > 0; end
  def remove(item, count)
    return false unless item == :TEA && tea >= count
    self.tea -= count
    true
  end
end
def pbMessage(text); ($messages ||= []) << text; end
def pbResolveBitmap(path); path.end_with?("NPC 01") ? path : nil; end
def check(label, result)
  raise "FAIL #{label}" unless result
  puts "PASS #{label}"
end

require File.expand_path("../scripts/battle_polish/KantoSaffronGates.rb", __dir__)

Dir.mktmpdir("blue-saffron-gates-") do |folder|
  Dir.chdir(folder) do
    gates = BlueKantoSaffronGates
    install = ([gates::CITY] + gates::GATES.keys + gates::GATES.values.map(&:first))
      .each_with_index.to_h { |source, i| [source, 300+i] }
    BlueKantoPilot.scope, BlueKantoPilot.local, BlueKantoPilot.active = install, {}, true
    FileUtils.mkdir_p("Data")
    File.write("Data/blue-kanto-install.json", "{}")
    install.values.each { |id| File.write(format("Data/Map%03d.rxdata", id), "fixture") }
    city = Game_Map.new
    check("native setup", city.setup(install[168]) == :native_setup)
    check("six city threshold tiles", city.events.size == 6)
    $map_factory = PokemonMapFactory.new
    $map_factory.destination = city
    $map_factory.maps = [city]
    routes = gates::GATES.map do |source, (route,outside,back,inside,arrival,guard,entries,landing)|
      gate = Game_Map.new
      gate.setup(install[source])
      outward, inward, npc = gate.events.values.map(&:raw)
      check("#{source}: outward is unconditional", outward.pages[0].list.map(&:code) == [201,0] &&
        outward.pages[0].list[0].parameters == [0,install[route],*back,0,1])
      check("#{source}: inward requires Tea check before transfer",
        inward.pages[0].list.map(&:code) == [111,201,412,0] && inward.pages[0].list[1].indent == 1 &&
        inward.pages[0].list[1].parameters == [0,install[168],*arrival,0,1])
      check("#{source}: native guard visible and city exits return to gate",
        npc.pages[0].graphic.character_name.include?("NPC 01") && entries.all? do |xy|
          e = city.events.values.find { |ev| [ev.x,ev.y] == xy }
          e && e.raw.pages[0].list[0].parameters == [0,install[source],*landing,0,1]
        end)
      [source, gate, inside, landing]
    end
    source, $game_map, inside, landing = routes.first
    $game_map.events.clear # simulate a stale save that never called setup
    check("loaded stale map receives its three events",
      Scene_Map.new.createSpritesets == :native_scene && $game_map.events.size == 3)
    check("repeat load does not duplicate", !gates.install($game_map) && $game_map.events.size == 3)
    $game_player = Game_Player.new(*landing, 2, false)
    interpreter = Struct.new(:running) { def running?; running; end }.new(false)
    $game_system = Struct.new(:map_interpreter).new(interpreter)
    $bag = Bag.new(0)
    # The native player rejected the facing Player Touch page. A deliberate
    # bump must still start our recognized door, but never in an interpreter.
    inward = $game_map.events[4101]
    interpreter.running = true
    check("bump never interrupts a running event",
      !$game_player.check_event_trigger_touch(2) && inward.starts == 0)
    interpreter.running = false
    $game_player.native_touch = true
    check("a native handled touch is never dispatched again",
      $game_player.check_event_trigger_touch(2) && inward.starts == 0)
    $game_player.native_touch = false
    check("bumping a directionally blocked city door starts its guarded event",
      $game_player.check_event_trigger_touch(2) && inward.starts == 1)
    $game_player.x, $game_player.y, $game_player.direction = 4, 2, 8
    outward = $game_map.events[4100]
    check("bumping the return door starts the unconditional route transfer without Tea",
      $game_player.check_event_trigger_touch(8) && outward.starts == 1 && $bag.tea == 0)
    $game_player.x, $game_player.y, $game_player.direction = *landing, 2
    check("walking against the closed threshold without Tea does not enter", !gates.enter_city?(source))
    check("legacy direct border cannot bypass the guard", !$map_factory.isPassableFromEdge?(-1, 2))
    $bag.tea = 1
    $game_player.direction = 8
    check("facing away does not consume Tea", !gates.enter_city?(source) && $bag.tea == 1)
    $game_player.direction = 2
    check("one Tea opens the gate from the adjacent tile", gates.enter_city?(source) && $bag.tea == 0)
    check("Tea is shared across all four gates of this save", routes.all? do |sid, map, point, _|
      $game_map = map
      $game_player.x, $game_player.y = point
      gates.enter_city?(sid)
    end)
    BlueKantoPilot.active = false
    foreign = Game_Map.new
    foreign.setup(install[57])
    check("no regional overlay or border lock in a different region",
          foreign.events.empty? && $map_factory.isPassableFromEdge?(-1, 2))
  end
end
