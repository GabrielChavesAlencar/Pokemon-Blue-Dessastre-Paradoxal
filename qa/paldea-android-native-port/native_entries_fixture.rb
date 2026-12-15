# Tests the candidate gates and delegation using only synthetic records.
load File.join(__dir__,"native_port_fixture.rb")
class Game_Map
  def valid?(x,y)
    x >= 0 && y >= 0 && x < 75 && y < 65
  end
  def passable?(_x,_y,d)
    ![4,6].include?(d) || !Thread.current[:test_no_vertical_or_side]
  end
  def events
    @events ||= {}
  end
  attr_reader :map_id
end
module RPG
  class Event
    attr_accessor :id,:name
    attr_reader :x,:y,:pages
    Page=Struct.new(:graphic,:trigger,:list)
    Graphic=Struct.new(:character_name,:direction)
    def initialize(x,y)
      @x,@y=x,y
      @pages=[Page.new(Graphic.new)]
    end
  end
  EventCommand=Struct.new(:code,:indent,:parameters)
end
class Game_Event
  def initialize(_id,event,_map)
    @event=event
  end
  def name;@event.name;end
  def x;@event.x;end
  def y;@event.y;end
end
def pbResolveBitmap(_path); true; end
module BlueRegions
  def self.known?(id)
    %w[KANTO PALDEA].include?(id)
  end
  def self.unlocked(_state)
    %w[PALDEA KANTO]
  end
end
module BlueRegionTravel
  DECADES_AGENT_GRAPHIC="stockRegionalAgent"
  class << self
    attr_accessor :installed_gate
    def installed?; installed_gate; end
    def destination(_state,key)
      [:stock_destination,key]
    end
    def source_valid?(state)
      [:stock_source,state]
    end
    def at_departure_town?(state)
      [:stock_departure,state]
    end
    def attach_agents(_map)
      :stock_attach
    end
  end
end
module BlueMapIDLabRegionalStart
  class << self
    attr_accessor :pending,:mutations
    def prologue_pending?(_region)
      @pending
    end
    def record_prologue_starter!(region,pokemon)
      @mutations << [:starter,region,pokemon]
      :success
    end
    def finish_prologue!(region)
      @mutations << [:finish,region]
    end
  end
end
module PaldeaOpeningStarter
  class << self
    attr_accessor :test_result
    def offer_physical(*)
      test_result
    end
  end
end
load File.join(__dir__,"payload/Data/blue-paldea-opening/Entries.rb")
E=BluePocoPaldeaEntries
E.instance_variable_set(:@ready,true)
BlueRegionTravel.singleton_class.prepend(E::Travel)
BlueRegionTravel.installed_gate=true
$data_tilesets=stock=(0...261).map{|i| Role.new(i,i==213 ? "BlueLab_UnovaOpening" : "Stock#{i}")}
source={"version"=>1,"current"=>"KANTO"}
paldea={"version"=>1,"current"=>"PALDEA"}
assert(BlueRegionTravel.destination(source,"PALDEA")==NATIVE::ARRIVAL,"Paldea target not exposed at the pinned native point")
assert(BlueRegionTravel.destination(source,"JOHTO")==[:stock_destination,"JOHTO"],"other destinations altered")
assert(BlueRegionTravel.destination(paldea,"KANTO")==[:stock_destination,"KANTO"],"return destination not delegated")
assert(BlueRegionTravel.destination(paldea,"PALDEA").nil?,"same-region target exposed")
assert(BlueRegionTravel.destination({"version"=>17,"current"=>"KANTO"},"PALDEA").nil?,"invalid state permitted")
assert(BlueRegionTravel.source_valid?(source)==[:stock_source,source],"existing source guard altered")
assert(BlueRegionTravel.source_valid?(paldea),"new source not recognized")
Thread.current[:test_no_vertical_or_side]=true
assert(BlueRegionTravel.destination(source,"PALDEA").nil?,"closed native terrain exposed")
Thread.current[:test_no_vertical_or_side]=nil
BlueRegionTravel.installed_gate=false
assert(BlueRegionTravel.destination(source,"PALDEA").nil? && !BlueRegionTravel.source_valid?(paldea),"unavailable installation exposed")
BlueRegionTravel.installed_gate=true
$PokemonGlobal=Struct.new(:blue_regions).new(paldea)
$game_map=Game_Map.new
$game_map.setup(8000)
assert(!BlueRegionTravel.at_departure_town?(paldea),"missing physical NPC accepted")
assert(BlueRegionTravel.attach_agents($game_map)==:stock_attach,"stock attach result changed")
assert($game_map.events.values.map{|a|[a.name,a.x,a.y]}==[[E::NPC_NAME,34,11]],"physical agent misplaced")
assert(BlueRegionTravel.at_departure_town?(paldea),"real physical departure no longer recognized")
BlueRegionTravel.attach_agents($game_map)
assert($game_map.events.length==1,"duplicated physical NPC")
occupied=Game_Map.new
occupied.setup(8000)
actor=RPG::Event.new(34,11)
actor.name="Original native actor"
occupied.events[33]=Game_Event.new(8000,actor,occupied)
BlueRegionTravel.attach_agents(occupied)
assert(occupied.events.size==1 && occupied.events[33].name=="Original native actor","native actor overwritten")
PaldeaOpeningStarter.singleton_class.prepend(E::PhysicalReceipt)
BlueMapIDLabRegionalStart.mutations=[]
BlueMapIDLabRegionalStart.pending=true
$player=Struct.new(:party).new([:sprigatito])
PaldeaOpeningStarter.test_result=:cancelled
assert(PaldeaOpeningStarter.offer_physical(4)==:cancelled && BlueMapIDLabRegionalStart.mutations.empty?,"cancelled starter wrote receipt")
PaldeaOpeningStarter.test_result=:granted
assert(PaldeaOpeningStarter.offer_physical(4)==:granted,"physical grant changed")
assert(BlueMapIDLabRegionalStart.mutations==[[:starter,"PALDEA",:sprigatito],[:finish,"PALDEA"]],"wrong native receipt")
puts "PASS: native regional gate, other destinations delegated, terrain fail closed, physical NPC no overwrite/duplication, and actual starter receipt only after grant."
class NativeTestGround
  attr_reader :width,:height,:events,:data
  def initialize
    @width,@height,@events=75,65,{}
    @data=self
  end
  def [](x,y,z)
    z==0 ? 385 : 0
  end
end
module GameData
  module TerrainTag
    def self.try_get(_tile); nil; end
  end
end
terrain_role=Struct.new(:terrain_tags,:passages,:priorities).new({385=>0},{385=>0},{385=>0})
NATIVE.singleton_class.send(:define_method,:load_data) { |_path| NativeTestGround.new }
fixture=NATIVE.instance_variable_get(:@data)
NATIVE.instance_variable_set(:@data,fixture.transform_values{|entry| entry.merge(set:terrain_role)}.freeze)
assert(NATIVE.boot_point?(NATIVE::INITIAL),"title walking point rejected with no player/event globals")
assert(NATIVE.boot_point?(NATIVE::ARRIVAL) && NATIVE.boot_point?(NATIVE::AGENT),"agent pair rejected")
terrain_role.passages[385]=15
assert(!NATIVE.boot_point?(NATIVE::INITIAL),"blocked title terrain accepted")
assert(!NATIVE.boot_point?([8333,1,1,2]),"unsigned map accepted at title")
puts "PASS: exact map-owner guard and pre-title geometry proof without initializing game events."
