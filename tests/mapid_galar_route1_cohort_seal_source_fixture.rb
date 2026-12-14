require "digest"
require_relative "../scripts/regions/GalarRoute1CohortSeal"
seal=BlueGalarRoute1CohortSeal
d=->(b){Digest::SHA256.hexdigest(b)}
source={"Data/Map7011.rxdata"=>"fresh 7011","Data/encounters.dat"=>"compiled stock and one Land row"}
opening=source.transform_values{|v|d.call(v)}
map=opening.fetch("Data/Map7011.rxdata")
binding=d.call("signed pickup binding")
seal::ORDER.each{|p|source["Runtime/"+p]="# must never be loaded by preflight\nraise "+p.inspect}
pickup="Runtime/GalarRoute01Pickups.rb"
source[pickup]+="\nREVISION_PINS = {\"#{map}\"=>\"#{binding}\"}.freeze\n"
row={"schema"=>seal::SCHEMA,"map_id"=>7011,"map_sha256"=>map,
     "encounter_data_sha256"=>opening.fetch("Data/encounters.dat"),"event_ids"=>seal::EVENTS,
     "generated_binding_sha256"=>binding,"generated_receipt_sha256"=>d.call("mirror receipt"),
     "scripts"=>seal::ORDER.to_h{|p|[p,d.call(source["Runtime/"+p])]},
     "candidate_load_order"=>seal::ORDER,"executable_activation"=>false,"native"=>false}
receipt_path="Runtime/route1_generated_pages_receipt.json"
mirror={"map"=>7011,"map_sha256"=>map,"binding_sha256"=>binding,"event_ids"=>seal::EVENTS,
        "files"=>row["scripts"].slice(*seal::ORDER.last(3)),"mirrors_only_changed_flags"=>true,
        "lifecycle_gate_required"=>true,"native"=>false,"installer"=>false}
source[receipt_path]=JSON.generate(mirror)
row["generated_receipt_sha256"]=d.call(source[receipt_path])
run=->(cfg,files=source,shared=opening,wrong=false) {
  bytes=JSON.generate(cfg)
  seal.prepare(manifest:bytes,pin:wrong ? "a"*64 : d.call(bytes),opening_files:shared,digest:d,
               read:->(path){files.fetch(path)})
}
good=run.call(row)
abort "signed availability preflight failed" unless good&.frozen?&&good[:native]==false&&
  good[:pickup_binding_sha256]==binding&&good[:verified_scripts].length==12&&good[:verified_scripts].values.all?(&:frozen?)
abort "accepted foreign seal" if run.call(row,source,opening,true)
bad_order=row.merge("candidate_load_order"=>seal::ORDER.reverse)
abort "accepted reordered scripts" if run.call(bad_order)
partial=source.reject{|k,_|k.end_with?("GalarRoute1InstallBoundary.rb")}
abort "accepted missing installer boundary" if run.call(row,partial)
tampered=source.merge(pickup=>"REVISION_PINS = {}.freeze")
rehashed=row.merge("scripts"=>row["scripts"].merge("GalarRoute01Pickups.rb"=>d.call(tampered[pickup])))
abort "accepted rehashed stock pickups" if run.call(rehashed,tampered)
abort "accepted unrelated encounter catalog" if run.call(row,source,opening.merge("Data/encounters.dat"=>"b"*64))
abort "accepted missing page receipt" if run.call(row,source.reject{|k,_|k==receipt_path})
unscoped=JSON.generate(mirror.merge("lifecycle_gate_required"=>false))
receipt_downgrade=row.merge("generated_receipt_sha256"=>d.call(unscoped))
abort "accepted unscoped receipt after rehash" if run.call(receipt_downgrade,source.merge(receipt_path=>unscoped))
abort "accepted live flag" if run.call(row.merge("executable_activation"=>true))
puts "MAPID_GALAR_G01B_ROUTE1_COHORT_PREFLIGHT_OK scripts=12 fail_closed=true native=false installer=false"

if ARGV[0]
  dir=File.realpath(ARGV.fetch(0))
  proof=JSON.parse(File.binread(File.join(dir,"receipt.json")))
  outer=File.binread(File.join(dir,"opening_manifest_candidate.json"))
  abort "opening manifest changed" unless d.call(outer)==proof.fetch("manifest_candidate_sha256")
  manifest=File.binread(File.join(dir,"opening_route1_boot_candidate.json"))
  payload=File.join(dir,"windows-layout")
  verified=seal.prepare(manifest:manifest,pin:proof.fetch("route1_boot_candidate_sha256"),
    opening_files:JSON.parse(outer).fetch("files"),digest:d,read:->(path){File.binread(File.join(payload,path))})
  abort "candidate cohort files were not fully verified" unless verified&&verified[:verified_scripts].size==12
  puts "MAPID_GALAR_G01B_ROUTE1_BUILT_COHORT_PREFLIGHT_OK scripts=12 pages=5 native=false"
end
