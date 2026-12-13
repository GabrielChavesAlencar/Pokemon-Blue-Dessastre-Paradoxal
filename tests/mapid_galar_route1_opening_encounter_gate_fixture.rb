require_relative "../scripts/regions/GalarWedgehurstChapter"
require_relative "../scripts/regions/GalarRoute1InstallBoundary"
def ck(v); raise "R01 Sonia release boundary" unless v; end
ck(!BlueGalarWedgehurstChapter.active)
ck(!BlueGalarRoute1InstallBoundary.activate!(map_pin:nil,art_pin:nil,grass:[],
    attest_map:->(*_){true},spawn_policy:->(*_){},sheet_for:->(*_){},rng:Random))
c=BlueGalarWedgehurstChapter.const_get(:Contract).allocate
class << c
  attr_accessor :receipt,:dex,:map_signature
  def current; receipt; end
  def dex_registered_live?; dex; end
  def verified_map?(map,role); role==:r01 && map && map.map_id==7011 && map_signature; end
end
$game_map=Struct.new(:map_id).new(7011)
c.dex=true
c.map_signature=true
ck(!c.route1_wild_ready?)
c.receipt={step:2}.freeze
ck(!c.route1_wild_ready?)
c.receipt={step:3}.freeze
c.dex=false
ck(!c.route1_wild_ready?)
c.dex=true
ck(c.route1_wild_ready?)
c.map_signature=false
ck(!c.route1_wild_ready?)
c.map_signature=true
$game_map.map_id=347
ck(!c.route1_wild_ready?)
puts "MAPID_GALAR_G01B_ROUTE1_SONIA_RELEASE_SOURCE_OK native=false installer=false"
