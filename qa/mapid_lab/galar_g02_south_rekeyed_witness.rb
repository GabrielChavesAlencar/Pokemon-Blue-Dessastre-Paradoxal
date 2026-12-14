# Authenticate the resealed railway, with the original Ruby map classes fixture.
# Still no Game.exe, no profile, and all gates remain unarmed.
original,rekeyed=ARGV
load File.expand_path("galar_g02_windows_rail_ruby_assets.rb",__dir__)
require "json"
root=File.realpath(rekeyed)
expect=JSON.parse(File.binread(File.join(root,"receipt.json")))
ck(expect["rekeyed_south"]&&expect["candidate_maps"]==15&&!expect["south_source_armed"]&&!expect["native"],
   "wrong unopened southern world")
signed=->(name){
  p=File.join(root,name)
  ck(File.file?(p)&&!File.symlink?(p)&&File.realpath(p).start_with?(root+File::SEPARATOR),"invalid role location")
  bytes=File.binread(p)
  ck(Digest::SHA256.hexdigest(bytes)==expect["files"].fetch(name),"wrong expanded world bytes")
  bytes
}
load File.join(root,"Runtime/GalarRailEngineEnvelope.rb")
Object.send(:remove_const,:BlueGalarRailCohortWitness)
eval(signed.call("Runtime/GalarRailCohortWitness.rb"),TOPLEVEL_BINDING,"ExpandedGalarRailWitness.rb",1)
cohort=signed.call("Runtime/rail-cohort-receipt.json")
rail=BlueGalarRailCohortWitness.prepare(receipt:cohort,receipt_sha:Digest::SHA256.hexdigest(cohort),
     read:signed,decode:->(bytes){Marshal.load(bytes)})
ck(rail,"cannot certify rail map templates with authentic southern events")
tiles=Marshal.load(signed.call("Data/Tilesets.rxdata"))
idx=Marshal.load(signed.call("Data/MapInfos.rxdata"))
ck([7002,7039,7042].all?{|n|idx.key?(n)}&&rail[:maps].size==4,"wrong persistent rail role or missing southern index")
rail[:maps].each do |role,conf|
  m=Marshal.load(signed.call("Data/Map#{conf[:id]}.rxdata"))
  adapted=Game_Map.new(conf[:id],m,tiles.fetch(m.tileset_id))
  ck(rail[:attest].call(adapted,role,conf[:sha256]),"rail role failed after the south merge")
  ck(m.events.keys.sort==[7305,7330,7331],"Meetup no longer has exact rail, Sonia and Rolling pages") if role==:meetup
end
puts "MAPID_GALAR_G02_SOUTH_REKEYED_RAIL_WITNESS_OK rail_roles=4 preserved_meetup_door=true native=false"
