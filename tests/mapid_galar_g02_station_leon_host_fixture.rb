require_relative "../scripts/regions/GalarStationLeonHost"
module EventHandlers;end
module BlueGalarFirstRailPort
  class << self;attr_accessor :received,:attach;end
  def self.install_leon_visibility!(**args);self.received=args;true;end
  def self.attach_leon_entry_refresh!;attach;end
end
module RPG
  Event=Struct.new(:id,:name,:x,:y,:pages)
end
Condition=Struct.new(:self_switch_valid,:self_switch_ch,:switch1_valid,:switch2_valid,:variable_valid)
Page=Struct.new(:through,:trigger,:graphic,:condition,:list)
Graphic=Struct.new(:character_name)
Command=Struct.new(:code)
early=Page.new(false,0,Graphic.new("NPC_SWSH_Leon"),Condition.new(false,"A"),[Command.new(355),Command.new(0)])
late=Page.new(true,0,Graphic.new(""),Condition.new(true,"A",false,false,false),[Command.new(0)])
actor=Object.new
actor.instance_variable_set(:@event,RPG::Event.new(2,"GALAR_B01_LEON_STATION",14,41,[early,late]))
town=Object.new
pin="a"*64
ready="b"*64
w=Object.new
w.define_singleton_method(:verify_role){|m,role,id,h| m.equal?(town)&&[role,id,h]==[:town,7001,pin]}
r={"schema"=>"mapid-galar-g02-station-leon-late-page-v1","role"=>"city","map"=>7001,"event"=>2,"actor"=>[14,41],
   "switch"=>"A","early_page_unchanged"=>true,"late_page_empty"=>true,"late_page_through"=>true,
   "source_map_sha256"=>"c"*64,"candidate_map_sha256"=>pin,"readiness_digest"=>ready,
   "mounted"=>false,"native"=>false,"installer"=>false}
active=true
setup=->(row,stale=false){
  raw=JSON.generate(row)
  BlueGalarStationLeonHost.prepare(receipt:raw,receipt_pin:stale ? "d"*64 : Digest::SHA256.hexdigest(raw),
    city_sha:pin,readiness_pin:ready,witness:w,rail:{station_leon_release:->(*){true}},isolated:-> {active})
}
def assert(v);raise "Station Leon host authorization failure" unless v;end
assert(setup.call(r,true).nil?)
assert(setup.call(r.merge("candidate_map_sha256"=>"e"*64)).nil?)
assert(setup.call(r.merge("installer"=>true)).nil?)
closed=setup.call(r)
assert(!closed.mount!)
assert(!BlueGalarFirstRailPort.received.fetch(:attest_city).call(town,pin))
BlueGalarFirstRailPort.attach=true
host=setup.call(r)
assert(host&&host.mount!&&!host.mount!)
cb=BlueGalarFirstRailPort.received
assert(cb[:verify_pages].call(actor)&&cb[:attest_city].call(town,pin))
assert(!cb[:attest_city].call(town,"d"*64)&&!cb[:attest_city].call(Object.new,pin))
late.list.unshift(Command.new(355))
assert(!cb[:verify_pages].call(actor))
late.list.shift
late.condition.self_switch_ch="B"
assert(!cb[:verify_pages].call(actor))
active=false
assert(!cb[:attest_city].call(town,pin))
puts "MAPID_GALAR_G02_LEON_SIGNED_HOST_SOURCE_OK isolated=true fail_closed=true native=false"
