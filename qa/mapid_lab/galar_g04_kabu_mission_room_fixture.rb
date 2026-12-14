require "json"
require "digest"
module BlueGalarRailEngineEnvelope
  def self.sha256(x);Digest::SHA256.hexdigest(x);end
end
def ck(ok,msg);raise msg unless ok;end
dir=ARGV.fetch(0)
r=JSON.parse(File.binread(File.join(dir,"receipt.json")))
code=File.binread(File.join(dir,"GalarKabuMissionHost.rb"))
ck(Digest::SHA256.hexdigest(code)==r["script"]&&r.values_at("doors_open","mission_active","native","installer")==[0,false,false,false],
    "signed Kabu role or scope missing")
eval(code,TOPLEVEL_BINDING,"GalarKabuMissionHost.rb",1)
m=BlueGalarKabuMissionHost
slots=r["contacts"].to_h{|k,v|[k.to_sym,v.transform_keys(&:to_sym).merge(species:v["species"].to_sym)]}
args={revision:r["revision"],map_id:r["map"],map_sha:r["map_pin"],contacts:slots,owner:->{nil},qualified:->(_){false},
  attest_map:->(*_){false},battle:->(*_){raise "wrong room may not start a battle"},
  attest_battle:->(*_){false},reset_runtime:->(*_){false}}
ck(!m.prepare(**args.merge(map_id:7103))&&!m.prepare(**args.merge(map_sha:"0"*64)),"unsigned arena substitution")
bad=slots.merge(vulpix:slots[:vulpix].merge(level:25))
ck(!m.prepare(**args.merge(contacts:bad)),"wrong target level accepted")
candidate=m.prepare(**args)
ck(candidate&&m.publish!(candidate)&&!candidate.enter!(nil)&&candidate.encounter!(:vulpix,nil)==:closed&&!candidate.finish!(nil),
   "gate fixture entered unqualified mission")
puts "MAPID_GALAR_G04_KABU_MISSION_ROOM_BINDING_FIXTURE_OK signed_room=true wrong_room_closed=true native=false"
