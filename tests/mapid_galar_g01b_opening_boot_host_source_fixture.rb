require "tmpdir"
require "fileutils"
require_relative "../scripts/regions/GalarOpeningBootHost"
host=BlueGalarOpeningBootHost
mode=ARGV.fetch(0)
def ck(value);raise "candidate boot source contract failed" unless value;end
def sha(bytes);Digest::SHA256.hexdigest(bytes);end
if mode=="built"
  out=File.realpath(ARGV.fetch(1))
  manifest=File.binread(File.join(out,"opening_manifest_candidate.json"))
  receipt=File.binread(File.join(out,"receipt.json"))
  loaded=[]
  refuse=->(*){raise "file preflight reached a live adapter"}
  result=host.boot!(root:File.join(out,"windows-layout"),manifest:manifest,manifest_pin:sha(manifest),
    receipt:receipt,receipt_pin:sha(receipt),isolated:-> {true},
    engine_load:->(name,bytes){loaded<<name;raise "mutable verified source" unless bytes.frozen?;false},
    decode_asset:refuse,live_dex:refuse,journey_ready:-> {true},appearance:refuse,link_region:refuse,
    rng:Random.new(5))
  ck(!result&&loaded==[host::PRELOAD.first])
  puts "MAPID_GALAR_G01B_OPENING_BUILT_HOST_FILES_OK no_code_executed=true native=false installer=false"
  exit
end
module BlueGalarOpeningAssetWitness
  def self.prepare(**options)
    raise "wrong asset witness request" unless options[:files].is_a?(Hash)&&options[:events].is_a?(Hash)
    self
  end
  def self.verified_load(*);:pinned_asset;end
  def self.verify_live(*);true;end
  def self.verify_role(*);true;end
  def self.verify_dex(*);true;end
  def self.resolve_route_role(*);:pinned_route;end
end
module BlueGalarOpeningLifecycleV2
  RegionStartBridge=Module.new
  def self.boot!(root:,manifest:,pin:,digest:,role_probe:,mount_weald:,mount_wedgehurst:,runtime_ready:)
    proof=JSON.parse(manifest)
    @ready=-> {@published==true&&runtime_ready.call==true}
    raise "premature boot" if @ready.call||digest.call(manifest)!=pin
    return false unless role_probe.call(root,proof,{7011=>[7261]})&&
      mount_weald.call(root,proof,@ready)&&mount_wedgehurst.call(root,proof,@ready)&&runtime_ready.call
    @published=true
  end
  def self.ready?; @ready&&@ready.call;end
end
module BlueGalarWealdOpeningPortV2
  def self.bind!(**options)
    raise "unauthenticated Weald asset" unless !options[:outer_ready].call&&
      options[:verified_load].call("Data/Map7021.rxdata","fixture")==:pinned_asset
    true
  end
  def self.after_mom(_);nil;end
end
module BlueGalarRoute1CandidateBoot
  def self.prepare(**options)
    raise "unproven Route 1" unless !options[:outer_ready].call&&
      options[:resolve_disk_role].call("body","hash")==:pinned_route&&
      options[:read].call("Runtime/foreign.rb").nil?
    proc do |_chapter,_map,_armed|
      boot=BlueGalarOpeningBootHost
      route=JSON.parse(options[:manifest])
      boot::ROUTE.all?{|name|options[:load_verified].call(name,"signed bytes "+name)}
    end
  end
end
module BlueGalarWedgehurstPreviewBinding
  def self.attach!(**options)
    raise "premature Wedgehurst publish" unless !options[:outer_ready].call&&
      options[:verify_blob].call(options[:payload],options[:pin])
    ARGV.fetch(0)!="wedge_failed"&&options[:start_encounters].call(Object.new,{},-> {false})
  end
end
Dir.mktmpdir do |root|
  dir=File.join(root,"Runtime")
  FileUtils.mkdir_p(dir)
  write=->(name,data){File.binwrite(File.join(dir,name),data);sha(data)}
  scripts=host::SCRIPT_NAMES.to_h{|name|[name,write.call(name,"signed bytes "+name)]}
  route={"candidate_load_order"=>host::ROUTE,"scripts"=>scripts.slice(*host::ROUTE)}
  route_pin=write.call("opening_route1_boot_candidate.json",JSON.generate(route))
  wedge=write.call("wedgehurst_manifest.json",'{"ships":"fixture only"}')
  pages=write.call("route1_generated_pages_receipt.json",'{"pages":"fixture only"}')
  ids=[7000,7001,7011,7012,7021,7022,7024,7025,7098]
  manifest=JSON.generate({"files"=>{},"maps"=>ids.to_h{|id|[id.to_s,[]]}}).freeze
  proof={"maps"=>ids,"manifest_candidate_sha256"=>sha(manifest),"runtime_scripts"=>scripts,
    "wedgehurst_data_sha256"=>wedge,"route1_boot_candidate_sha256"=>route_pin,"route1_generated_pages_sha256"=>pages,
    "route1_script_count"=>12,"route1_page_count"=>5,
    "lifecycle_callback_loaded"=>false,"natural_producers_loaded"=>false,"new_game_enabled"=>false,
    "native"=>false,"installer"=>false}
  receipt=JSON.generate(proof).freeze
  loaded=[]
  linked=[]
  isolated=true
  loader=->(name,bytes){loaded<<name;bytes.frozen?&&bytes=="signed bytes "+name}
  run=-> {host.boot!(root:root,manifest:manifest,manifest_pin:sha(manifest),receipt:receipt,receipt_pin:sha(receipt),
    isolated:-> {isolated},engine_load:loader,decode_asset:->(_){nil},live_dex:-> {[]},
    journey_ready:-> {true},appearance:->(_){:ZACIAN},link_region:->(mod){linked<<mod;true},rng:Random.new(1))}
  spec=host::ROUTE.last
  broken=File.join(dir,spec)
  original=File.binread(broken)
  File.binwrite(broken,"broken")
  ck(!run.call&&loaded.empty?&&linked.empty?)
  File.binwrite(broken,original)
  isolated=false
  ck(!run.call&&loaded.empty?&&linked.empty?)
  isolated=true
  outcome=run.call
  if mode=="wedge_failed"
    ck(!outcome&&loaded==host::PRELOAD&&linked.empty?&&!BlueGalarOpeningLifecycleV2.ready?)
  else
    ck(outcome&&loaded==host::PRELOAD+host::ROUTE&&linked==[BlueGalarOpeningLifecycleV2::RegionStartBridge]&&
      BlueGalarOpeningLifecycleV2.ready?)
    isolated=false
    ck(!BlueGalarOpeningLifecycleV2.ready?)
  end
  ck(!run.call)
end
puts "MAPID_GALAR_G01B_OPENING_BOOT_HOST_SOURCE_OK mode=#{mode} runtime_verified=true native=false installer=false"
