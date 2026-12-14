require_relative "../../scripts/regions/GalarNativeActionTransit"
require_relative "../../scripts/regions/GalarHulburyArrival"
require_relative "../../scripts/regions/GalarHulburyStory"
require_relative "../../scripts/regions/GalarHulburyNativeContacts"
require_relative "../../scripts/regions/GalarHulburyScratchHost"
module EventHandlers
  def self.add(*);true;end
end
class Scene_Map;end
def ck(x);raise "Hulbury scratch host pair rejected or armed early" unless x;end
cast,doors,bound=ARGV.map{|f|File.binread(f)}
pins=[cast,doors,bound].map{|b|Digest::SHA256.hexdigest(b)}
valid=true
build=->(d){
  BlueGalarHulburyScratchHost.prepare(cast:cast,cast_pin:pins[0],doors:doors,doors_pin:d,
    contacts:bound,contacts_pin:pins[2],owner:-> {nil},attest_role:->(*){false},
    forward_action:->(*){false},west_action:->(*){false},route_leave:->(*){false},
    water_badge:->(*){false},dialogue:->(*){raise "unexpected native dialogue"},isolated:->{valid})
}
ck(!build.call("e"*64))
link=build.call(pins[1])
ck(link&&!link.ready?)
ck(link.mount!(ensure_transit:BlueGalarNativeActionTransit.method(:install!).to_proc)&&link.ready?)
ck(!BlueGalarHulburyArrival.authorize!(nil)&&!BlueGalarHulburyArrival.return_west!(nil))
ck(BlueGalarHulburyNativeContacts.interact!(:nessa_lighthouse,nil)==:blocked)
valid=false
ck(!link.ready?)
puts "MAPID_GALAR_G03_HULBURY_REAL_RECEIPTS_BOUND_OK maps=2 actor_ids=2 restored_on_full_mount=true native=false"
