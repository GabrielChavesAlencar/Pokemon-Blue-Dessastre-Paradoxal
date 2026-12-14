require_relative "../scripts/regions/GalarRailRuntimeBinding"
module BlueGalarFirstRailJourney
  PINS={}
  class << self;attr_accessor :observe,:callbacks;end
  def self.configure!(revision:,**c)
    raise "unsealed" unless PINS.key?(revision)
    self.callbacks=c
    raise "half-boot enabled Action" if c[:attest_map].call(:map,:city,:pin)
    Object.new
  end
  def self.install_observer!;observe;end
end
Station=Struct.new(:ok,:calls) do
  def mount!;self.calls+=1;ok;end
end
digest="a"*64
BlueGalarFirstRailJourney::PINS[digest]=digest
legitimate=true
isolation=true
world=true
rail={same_starter:->(m){m==:meta ? :same : nil},
      legitimate_band:->(m){m==:meta&&legitimate}}
w={maps:{city:7001},attest:->(m,r,h){[m,r,h]==[:map,:city,:pin]},digest:digest}
r={"schema"=>"mapid-galar-g02-stock-rail-audit-v1","stock_commit"=>BlueGalarRailRuntimeBinding::STOCK,
   "wild_hall_production_id"=>nil,"wild_hall_qa_only"=>7099,"checked_peer_ids"=>[7023,7038,7099],"inventory_sha256"=>"b"*64,
   "stock_maps"=>207,"transfer_commands"=>1123,"stock_fixed_transfers_complete"=>true,"candidate_world_scan_required"=>true,
   "dynamic_script_transfers_claimed"=>false,"installer"=>false,"native"=>false,"mounted"=>false}
host=lambda do |raw,s,pin=nil|
  b=JSON.generate(raw)
  BlueGalarRailRuntimeBinding.prepare(witness:w,rail_port:rail,station_host:s,stock_audit:b,
    stock_audit_pin:pin||Digest::SHA256.hexdigest(b),verify_world:->(x,d){world&&x.equal?(w[:maps])&&d==digest},
    isolated:-> {isolation})
end
def ck(ok);raise "rail runtime contract enabled invalid state" unless ok;end
s=Station.new(true,0)
ck(!host.call(r,s,"c"*64)&&!host.call(r.merge("stock_maps"=>206),s)&&!host.call(r.merge("wild_hall_production_id"=>7099),s))
world=false
ck(!host.call(r,s))
world=true
failed=host.call(r,s)
ck(!failed.mount!(revision:digest)&&s.calls==0)
cc=BlueGalarFirstRailJourney.callbacks
ck(!cc[:attest_map].call(:map,:city,:pin)&&cc[:same_starter].call(:meta).nil?)
BlueGalarFirstRailJourney.observe=true
ok=host.call(r,s)
ck(ok.mount!(revision:digest)&&s.calls==1&&!ok.mount!(revision:digest))
cc=BlueGalarFirstRailJourney.callbacks
ck(cc[:attest_map].call(:map,:city,:pin)&&cc[:same_starter].call(:meta)==:same&&cc[:legitimate_band].call(:meta))
legitimate=false
ck(!cc[:legitimate_band].call(:meta))
isolation=false
ck(!cc[:attest_map].call(:map,:city,:pin)&&cc[:same_starter].call(:meta).nil?)
puts "MAPID_GALAR_G02_RAIL_RUNTIME_BINDING_SOURCE_OK gates=4 partial_boot_closed=true native=false"
