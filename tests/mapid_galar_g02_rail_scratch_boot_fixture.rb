require_relative "../scripts/regions/GalarRailScratchBoot"
module BlueGalarRailCohortWitness
  def self.prepare(**args);@proof;end
  def self.proof=(x);@proof=x;end
end
module BlueGalarFirstRailPort
  def self.prepare(**p);p;end
end
module BlueGalarStationLeonHost
  def self.prepare(**p);p;end
end
module BlueGalarRailRuntimeBinding
  def self.prepare(**p)
    return nil unless p[:verify_world].call(p[:witness][:maps],p[:witness][:digest]) &&
      p[:station_host][:witness].verify_role(:town,:town,7001,p[:station_host][:city_sha])
    p
  end
end
def check(t);raise "rail boot accepted mismatched audit" unless t;end
d="a"*64
h="b"*64
o="c"*64
isolation=true
opening=true
match=true
leon={"candidate_map_sha256"=>h,"readiness_digest"=>"d"*64}
bytes=JSON.generate(leon)
lp=Digest::SHA256.hexdigest(bytes)
cohort={"maps"=>{"city"=>{"sha256"=>h}},"journey_digest"=>d,
        "files"=>{"Runtime/station-leon-late-page-receipt.json"=>lp}}
c=JSON.generate(cohort)
cp=Digest::SHA256.hexdigest(c)
world={"schema"=>"mapid-galar-g02-final-scratch-world-audit-v1","rail_cohort_receipt_sha256"=>cp,
       "rail_journey_digest"=>d,"opening_sha256"=>o,"reviewed_maps"=>12,"guarded_rail_transfers"=>6,
       "stock_inventory_audit_still_required"=>true,"native"=>false,"installer"=>false,"mounted"=>false}
maps={city:7001}
BlueGalarRailCohortWitness.proof={digest:d,maps:maps,attest:->(m,r,p){[m,r,p]==[:town,:city,h]}}
launch=->(w){raw=JSON.generate(w);BlueGalarRailScratchBoot.prepare(cohort:c,cohort_pin:cp,
  world_audit:raw,world_audit_pin:Digest::SHA256.hexdigest(raw),stock_audit:"fixture",stock_audit_pin:"fixture",
  leon:bytes,leon_pin:lp,opening_pin:o,read:->(*){nil},decode:->(*){nil},
  isolated:->{isolation},world_live:->(ms,di,pin){match&&ms.equal?(maps)&&di==d&&pin==Digest::SHA256.hexdigest(raw)},
  opening_ready:->{opening},read_starter:->(*){},read_band:->(*){})}
check(!launch.call(world.merge("guarded_rail_transfers"=>5)))
check(!launch.call(world.merge("rail_cohort_receipt_sha256"=>"0"*64)))
check(!launch.call(world.merge("installer"=>true)))
match=false
check(!launch.call(world))
match=true
r=launch.call(world)
check(r&&r[:rail_port][:outer_ready].call)
opening=false
check(!r[:rail_port][:outer_ready].call)
isolation=false
check(!launch.call(world))
puts "MAPID_GALAR_G02_RAIL_SCRATCH_BOOT_SOURCE_OK seals_joined=true mounted=false native=false"
