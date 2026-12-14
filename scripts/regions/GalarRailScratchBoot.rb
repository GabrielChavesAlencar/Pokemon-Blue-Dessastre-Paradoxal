# Temporary Windows host entry; requiring it never arms the railway.
require "digest"
require "json"

module BlueGalarRailScratchBoot
  def self.prepare(cohort:,cohort_pin:,world_audit:,world_audit_pin:,stock_audit:,stock_audit_pin:,
                   leon:,leon_pin:,opening_pin:,read:,decode:,isolated:,world_live:,
                   opening_ready:,read_starter:,read_band:)
    return nil unless [read,decode,isolated,world_live,opening_ready,read_starter,read_band].all?{|f|f.is_a?(Proc)} &&
      isolated.call==true && hash?(opening_pin) &&
      [BlueGalarRailCohortWitness,BlueGalarFirstRailPort,BlueGalarStationLeonHost,
       BlueGalarRailRuntimeBinding].all?{|x|x.is_a?(Module)}
    q=json(cohort,cohort_pin,30000)
    b=json(world_audit,world_audit_pin,4096)
    l=json(leon,leon_pin,4096)
    return nil unless q&&b&&l&&hash?(q["journey_digest"])&&
      b["schema"]=="mapid-galar-g02-final-scratch-world-audit-v1"&&
      b.values_at("opening_sha256","rail_cohort_receipt_sha256","rail_journey_digest")==
        [opening_pin,cohort_pin,q["journey_digest"]]&&
      b.values_at("reviewed_maps","guarded_rail_transfers","stock_inventory_audit_still_required",
        "native","installer","mounted")==[12,6,true,false,false,false]&&
      l["candidate_map_sha256"]==q.dig("maps","city","sha256")&&
      q.dig("files","Runtime/station-leon-late-page-receipt.json")==leon_pin
    witness=BlueGalarRailCohortWitness.prepare(receipt:cohort,receipt_sha:cohort_pin,read:read,decode:decode)
    return nil unless witness&&witness[:digest]==q["journey_digest"]
    active=-> { isolated.call==true&&opening_ready.call==true }
    port=BlueGalarFirstRailPort.prepare(outer_ready:active,attest_map:witness[:attest],
      read_starter:read_starter,read_band:read_band)
    tw=TownWitness.new(witness[:attest])
    station=BlueGalarStationLeonHost.prepare(receipt:leon,receipt_pin:leon_pin,
      city_sha:l["candidate_map_sha256"],readiness_pin:l["readiness_digest"],witness:tw,rail:port,isolated:isolated)
    verify_world=->(maps,digest){
      isolated.call==true&&digest==witness[:digest]&&maps.equal?(witness[:maps])&&
        world_live.call(maps,digest,world_audit_pin)==true
    }
    BlueGalarRailRuntimeBinding.prepare(witness:witness,rail_port:port,station_host:station,
      stock_audit:stock_audit,stock_audit_pin:stock_audit_pin,verify_world:verify_world,isolated:isolated)
  rescue StandardError
    nil
  end

  def self.hash?(s);s.is_a?(String)&&s.match?(/\A[a-f0-9]{64}\z/);end
  def self.json(b,h,size)
    return nil unless b.is_a?(String)&&b.bytesize.between?(1,size)&&hash?(h)&&Digest::SHA256.hexdigest(b)==h
    r=JSON.parse(b)
    r if r.is_a?(Hash)
  end
  private_class_method :hash?,:json

  class TownWitness
    def initialize(read);@read=read;end
    def verify_role(map,role,id,pin);role==:town&&id==7001&&@read.call(map,:city,pin)==true;end
  end
  private_constant :TownWitness
end
