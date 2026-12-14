require "digest"
require_relative "../scripts/regions/GalarRoute1CohortSeal"
seal=BlueGalarRoute1CohortSeal
d=->(b){Digest::SHA256.hexdigest(b)}
source={"Data/Map7011.rxdata"=>"fresh 7011","Data/encounters.dat"=>"compiled stock and one Land row"}
seal::SPECIES.each{|species|source["Graphics/Characters/Followers/#{species}.png"]=species}
grass=[8,10,11,13].each_with_index.flat_map{|n,y|(0...n).map{|x|[x,y*2]}}
opening=source.transform_values{|v|d.call(v)}
map=opening.fetch("Data/Map7011.rxdata")
binding=d.call("signed pickup binding")
seal::ORDER.each{|p|source["Runtime/"+p]="# must never be loaded by preflight\nraise "+p.inspect}
pickup="Runtime/GalarRoute01Pickups.rb"
source[pickup]+="\nREVISION_PINS = {\"#{map}\"=>\"#{binding}\"}.freeze\n"
row={"schema"=>seal::SCHEMA,"map_id"=>7011,"map_sha256"=>map,
     "encounter_data_sha256"=>opening.fetch("Data/encounters.dat"),"event_ids"=>seal::EVENTS,"grass"=>grass,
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
abort "accepted merged grass bands" if run.call(row.merge("grass"=>grass.map{|x,y|[x,y/2]}))
missing_sheet="Graphics/Characters/Followers/NICKIT.png"
abort "accepted a missing visible sheet" if run.call(row,source.reject{|k,_|k==missing_sheet})
abort "accepted live flag" if run.call(row.merge("executable_activation"=>true))
puts "MAPID_GALAR_G01B_ROUTE1_COHORT_PREFLIGHT_OK scripts=12 fail_closed=true native=false installer=false"

# Test only the boot wiring, never evaluate the fixture's Ruby payloads.
require_relative "../scripts/regions/GalarRoute1CandidateBoot"
module RPG
  Map=Struct.new(:width,:height,:events,:tileset_id)
end
module BlueGalarRoute01NativePages
  def self.adopt_compiled!(raw,role,revision:,binding_sha256:,verify_disk:,digest:,scope_ready:)
    raise "incorrect prepared pickup context" unless verify_disk.call(raw,role,revision)&&
      digest.call("signed pickup binding")==binding_sha256&&scope_ready.call==false
    @bound=true
  end
  def self.bound?;@bound==true;end
  def self.authentic_runtime?(map);map==:exact_map;end
end
module BlueGalarRoute1FieldSheetBinding
  def self.bind(hashes:)
    raise "wrong sheets" unless hashes.keys.sort==[:NICKIT,:ROOKIDEE,:SKWOVET,:WOOLOO]
    ->(_){nil}
  end
end
module BlueGalarRoute1InstallBoundary
  def self.activate!(**options)
    @ready=options.fetch(:scope_ready)
    live=options.fetch(:attest_map)
    raise "unsealed encounter scope" unless !@ready.call &&
      live.call(:exact_map,options.fetch(:map_pin)) &&
      !live.call(:foreign,options.fetch(:map_pin)) && options.fetch(:grass).size==42
    true
  end
  def self.ready?;@ready.call;end
end
raw=RPG::Map.new(30,26,seal::EVENTS.to_h{|id|[id,:fixture]},9)
role=Struct.new(:id,:tileset_name).new(9,"QA_Galar_Peer_7011")
chapter=Object.new
def chapter.route1_wild_ready?;false;end
body=JSON.generate(row)
files=source.dup
loaded=[]
outer=false
inner=false
stage=->(pass_files,attempts=loaded){BlueGalarRoute1CandidateBoot.prepare(manifest:body,pin:d.call(body),
  opening_files:opening,digest:d,read:->(name){pass_files.fetch(name)},
  outer_ready:-> {outer},load_verified:->(name,bytes){attempts<<name;bytes.frozen?&&bytes==source.fetch("Runtime/"+name)},
  resolve_disk_role:->(bytes,revision){[raw,role] if bytes.frozen?&&d.call(bytes)==revision},
  verify_live:->(_map,revision){revision==map},rng:Random.new(2))}
row_for_host={id:7011,sha256:map,size:[30,26]}
armed=-> {inner}
abort "incomplete cohort prepared code loader" if stage.call(partial)
boot=stage.call(files)
abort "no prepared callback" unless boot.is_a?(Proc)
abort "unexpected load on failed target" if boot.call(chapter,row_for_host.merge(id:7000),armed)||!loaded.empty?
outer=true
abort "loaded after publication" if boot.call(chapter,row_for_host,armed)||!loaded.empty?
outer=false
abort "signed callback did not mount" unless boot.call(chapter,row_for_host,armed)&&loaded==seal::ORDER
abort "published prematurely" if BlueGalarRoute1InstallBoundary.ready?||boot.call(chapter,row_for_host,armed)
outer=true
abort "activated without chapter readiness" if BlueGalarRoute1InstallBoundary.ready?
inner=true
abort "did not arm under both publication gates" unless BlueGalarRoute1InstallBoundary.ready?
outer=false
abort "survived loss of outer gate" if BlueGalarRoute1InstallBoundary.ready?
puts "MAPID_GALAR_G01B_ROUTE1_CANDIDATE_BOOT_WIRING_OK scripts=12 gameplay=false installer=false"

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
