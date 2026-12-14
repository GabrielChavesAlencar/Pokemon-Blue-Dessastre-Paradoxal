require "json"
require "digest"
module BlueGalarRailEngineEnvelope
  def self.sha256(b); Digest::SHA256.hexdigest(b); end
end
require_relative "../scripts/regions/GalarNativeActionTransit"
path=ARGV.fetch(0)
receipt=JSON.parse(File.read(File.join(path,"receipt.json")),symbolize_names:true)
raw=File.binread(File.join(path,"GalarNorthCityGate.rb"))
raise "candidate digest changed" unless Digest::SHA256.hexdigest(raw)==receipt.fetch(:script)
eval(raw, TOPLEVEL_BINDING, "GalarNorthCityGate.rb", 1)
def check(value); raise "hammerlocke north scope mismatch" unless value; end
rows=receipt.fetch(:rows)
maps=receipt.fetch(:maps).transform_keys{|k|k.to_s.to_i}
story=Object.new
def story.next_event; :badge_guard; end
def story.observe(*); false; end
def story.allow?(*); false; end
settings={cohort:receipt.fetch(:cohort),seats:rows,maps:maps,story:story,
  owner:-> { nil },attest:->(*) { false },contact:->(*) { nil }}
check(receipt.values_at(:armed,:native,:prior_vault_and_roads_retained,:city_receipt_rekey_required)==[false,false,true,true])
check(BlueGalarNativeActionTransit::ALLOWED.fetch(:hammerlocke_north)==
  {north_city_gate:[7055,7005],city_to_hills:[7005,7055]})
check(!BlueGalarNorthCityGate.prepare(**settings.merge(cohort:"0"*64)))
wrong=rows.merge(city_to_hills:rows.fetch(:city_to_hills).merge(target:[7055,28,4,2]))
check(!BlueGalarNorthCityGate.prepare(**settings.merge(seats:wrong)))
binding=BlueGalarNorthCityGate.prepare(**settings)
check(binding&&BlueGalarNorthCityGate.publish!(binding)&&!BlueGalarNorthCityGate.publish!(binding))
check(!BlueGalarNorthCityGate.authorize!(:north_city_gate,nil))
puts "MAPID_GALAR_G04_HAMMERLOCKE_NORTH_SCOPE_FIXTURE_OK wrong_pin_closed=true unsigned_contact_closed=true native=false"
