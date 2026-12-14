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
p=BlueGalarFirstRailPort.prepare(outer_ready:-> {armed},attest_map:->(map,role,pin){
  map==:actual&&role==:wild_hall&&pin=="a"*64},read_starter:->(_){starter},read_band:->(_){receipt})
def ck(ok);raise "rail adapter published a false state" unless ok;end
s,b,m=p.values_at(:same_starter,:legitimate_band,:attest_map)
meta=$PokemonGlobal
ck(!b.call(meta)&&!s.call(meta)&&!m.call(:actual,:wild_hall,"a"*64))
armed=true
ck(b.call(meta)&&s.call(meta)==starter&&m.call(:actual,:wild_hall,"a"*64))
ck(!m.call(:actual,:city,"a"*64)&&!b.call(Object.new))
receipt=band.merge(starter_personal_id:45)
ck(!b.call(meta))
receipt=band
BlueRegions.region="KANTO"
ck(!b.call(meta)&&!m.call(:actual,:wild_hall,"a"*64))
BlueRegions.region="GALAR"
ck(BlueGalarFirstRailJourney::PINS.empty?&&BlueGalarFirstRailJourney.active.nil?)
armed=false
ck(!b.call(meta))
puts "MAPID_GALAR_G02_FIRST_RAIL_PORT_SOURCE_OK prior_native_anchor=49094103778 same_owner=true native=false"
