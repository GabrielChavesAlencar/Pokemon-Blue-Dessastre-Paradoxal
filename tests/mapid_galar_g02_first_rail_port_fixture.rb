require_relative "../scripts/regions/GalarFirstRailJourney"
require_relative "../scripts/regions/GalarFirstRailPort"
module BlueRegions
  def self.snapshot;{"current"=>@region};end
  def self.region=(value);@region=value;end
end
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(12)
BlueRegions.region="GALAR"
armed=false
starter={owner_id:12,personal_id:44}.freeze
band={schema:1,owner_id:12,starter_personal_id:44,item: :BLUE_GALAR_DYNAMAXBAND,source: :magnolia_exchange}.freeze
receipt=band
leon=Struct.new(:map_id,:name,:x,:y).new(7001,"GALAR_B01_LEON_STATION",14,41)
city=Struct.new(:map_id,:events).new(7001,{2=>leon})
$game_map=city
p=BlueGalarFirstRailPort.prepare(outer_ready:-> {armed},attest_map:->(map,role,pin){
  (map==:actual&&role==:wild_hall&&pin=="a"*64)||(map.equal?(city)&&role==:city&&pin=="f"*64)},read_starter:->(_){starter},read_band:->(_){receipt})
def ck(ok);raise "rail adapter published a false state" unless ok;end
s,b,m=p.values_at(:same_starter,:legitimate_band,:attest_map)
meta=$PokemonGlobal
ck(!b.call(meta)&&!s.call(meta)&&!m.call(:actual,:wild_hall,"a"*64))
release=p.fetch(:station_leon_release)
before=Marshal.dump(meta)
ck(!release.call(city,leon,"f"*64))
armed=true
ck(release.call(city,leon,"f"*64)&&!release.call(city,leon,"e"*64)&&!release.call(city,leon.dup,"f"*64))
ck(b.call(meta)&&s.call(meta)==starter&&m.call(:actual,:wild_hall,"a"*64))
ck(!m.call(:actual,:city,"a"*64)&&!b.call(Object.new))
receipt=band.merge(starter_personal_id:45)
ck(!b.call(meta)&&!release.call(city,leon,"f"*64))
receipt=band
BlueRegions.region="KANTO"
ck(!b.call(meta)&&!m.call(:actual,:wild_hall,"a"*64)&&!release.call(city,leon,"f"*64))
BlueRegions.region="GALAR"
ck(BlueGalarFirstRailJourney::PINS.empty?&&BlueGalarFirstRailJourney.active.nil?)
armed=false
ck(!b.call(meta))
ck(Marshal.dump(meta)==before)
puts "MAPID_GALAR_G02_STATION_LEON_PHASE_GATE_OK keeps_early_contact=true paired_with_band=true writes=0 native=false"
puts "MAPID_GALAR_G02_FIRST_RAIL_PORT_SOURCE_OK prior_native_anchor=49094103778 same_owner=true native=false"

# Simulate the stock refresh reading the signed late page's self switch.
class Game_SelfSwitches
  def initialize;@data={};end
  def [](key);@data[key]==true;end
  def []=(key,value);@data[key]=value;end
end
class Game_Event
  attr_reader :map_id,:id,:name,:x,:y,:hidden,:other_switch
  attr_accessor :nested,:explode
  def initialize(id,name,x,y)
    @map_id,@id,@name,@x,@y=7001,id,name,x,y
  end
  def refresh
    raise "fixture refresh error" if @explode
    @nested.refresh if @nested
    @hidden=$game_self_switches[[7001,2,"A"]]
    @other_switch=$game_self_switches[[7001,2,"B"]]
    :stock_return
  end
end
$game_self_switches=Game_SelfSwitches.new
$game_self_switches[[7001,2,"B"]]=true
real_leon=Game_Event.new(2,"GALAR_B01_LEON_STATION",14,41)
other=Game_Event.new(7241,"other event",8,6)
city.events[2]=real_leon
city.events[7241]=other
real_leon.nested=other
sig=true
ck(BlueGalarFirstRailPort.install_leon_visibility!(city_sha:"f"*64,
  verify_pages:->(a){a.equal?(real_leon)&&sig},
  attest_city:->(town,hash){town.equal?(city)&&hash=="f"*64},
  release:release))
serialized_switches=Marshal.dump($game_self_switches)
ck(real_leon.refresh==:stock_return&&!real_leon.hidden&&real_leon.other_switch)
armed=true
ck(real_leon.refresh==:stock_return&&real_leon.hidden&&!other.hidden)
ck(!$game_self_switches[[7001,2,"A"]]&&Marshal.dump($game_self_switches)==serialized_switches)
ck(Marshal.dump(real_leon).is_a?(String))
receipt=band.merge(owner_id:13)
ck(real_leon.refresh==:stock_return&&!real_leon.hidden)
receipt=band
sig=false
ck(real_leon.refresh==:stock_return&&!real_leon.hidden)
sig=true
BlueRegions.region="KANTO"
ck(real_leon.refresh==:stock_return&&!real_leon.hidden)
BlueRegions.region="GALAR"
other.explode=true
begin
  real_leon.refresh
  ck(false)
rescue RuntimeError => e
  ck(e.message=="fixture refresh error")
end
ck(Thread.current[:blue_galar_rail_leon_refresh].nil? &&
  Marshal.dump($game_self_switches)==serialized_switches)
puts "MAPID_GALAR_G02_LEON_VIRTUAL_PAGE_SOURCE_OK no_switch_writes=true scoped=true native=false"

module EventHandlers
  @hooks={}
  def self.add(event,name,fn);@hooks[[event,name]]=fn;end
  def self.enter_from(previous)
    @hooks.fetch([:on_enter_map,:blue_galar_station_leon_refresh]).call(previous)
  end
end
other.explode=false
ck(BlueGalarFirstRailPort.attach_leon_entry_refresh!)
ck(!BlueGalarFirstRailPort.attach_leon_entry_refresh!)
# Cold factory rehydration: distinct native objects, same town and owner.
cold_leon=Marshal.load(Marshal.dump(real_leon))
city=city.class.new(7001,{2=>cold_leon})
$game_map=city
real_leon=cold_leon
ck(EventHandlers.enter_from(7023)==true&&cold_leon.hidden)
$player=$player.class.new(13)
ck(EventHandlers.enter_from(7001)==true&&!cold_leon.hidden)
$player=$player.class.new(12)
ck(BlueGalarFirstRailPort.refresh_current_leon!&&cold_leon.hidden)
$game_map=city.class.new(7002,{2=>cold_leon})
ck(!EventHandlers.enter_from(7001)&&cold_leon.hidden)
ck(Marshal.dump($game_self_switches)==serialized_switches)
puts "MAPID_GALAR_G02_LEON_ENTRY_REFRESH_SOURCE_OK cold_owner_checked=true no_switch_writes=true native=false"
