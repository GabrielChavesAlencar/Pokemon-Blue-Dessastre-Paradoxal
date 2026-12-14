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
