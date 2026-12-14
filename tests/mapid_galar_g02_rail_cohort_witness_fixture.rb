require_relative "../scripts/regions/GalarRailCohortWitness"
module RPG
  Map=Struct.new(:width,:height,:tileset_id,:encounter_list,:events,:data)
end
Tiles=Struct.new(:id,:tileset_name,:passages,:priorities,:terrain_tags)
Game_Map=Struct.new(:map_id,:width,:height,:tileset_id,:encounter_list,:events,:data,
                    :passages,:priorities,:terrain_tags)
roles=BlueGalarRailCohortWitness::ROLE
ev=BlueGalarRailCohortWitness::EVENTS
tiles=[nil]
blobs={}
r={"schema"=>"mapid-galar-g02-rail-combined-scratch-v1","maps"=>{},"roles"=>{},"files"=>{},
   "mounted"=>false,"installer"=>false,"cold_start_native"=>false,"activation_permitted"=>false,
   "wild_hall_production_id"=>nil,"wild_hall_qa_only"=>7099,"journey_digest"=>"0"*64}
live={}
roles.each do |role,(id,w,h)|
  slot=tiles.size
  tile=Tiles.new(slot,"QA_Galar#{slot}",[0,1],[2,3],[0,5])
  tiles<<tile
  pages=ev.fetch(role).to_h{|i|[i,[i,"signed action"]] }
  m=RPG::Map.new(w,h,slot,[],pages,["signed plane",slot])
  path="Data/Map#{id}.rxdata"
  blobs[path]=Marshal.dump(m)
  r["maps"][role.to_s]={"id"=>id,"size"=>[w,h],"sha256"=>Digest::SHA256.hexdigest(blobs[path])}
  if role!=:city
    atlas="Graphics/Tilesets/#{tile.tileset_name}.png"
    blobs[atlas]="fixture atlas #{slot}"
    r["roles"][role.to_s]={"id"=>id,"tileset"=>slot,"atlas"=>atlas,
                          "atlas_sha256"=>Digest::SHA256.hexdigest(blobs[atlas])}
  end
  v=pages.transform_values do |e|
    x=Object.new
    x.instance_variable_set(:@event,e)
    x
  end
  live[role]=Game_Map.new(id,w,h,slot,[],v,m.data,tile.passages,tile.priorities,tile.terrain_tags)
end
blobs["Data/Tilesets.rxdata"]=Marshal.dump(tiles)
r["files"]=blobs.transform_values{|b|Digest::SHA256.hexdigest(b)}
mk=lambda do |x,wrong=nil|
  b=JSON.generate(x)
  BlueGalarRailCohortWitness.prepare(receipt:b,receipt_sha:wrong||Digest::SHA256.hexdigest(b),
    read:->(p){blobs[p]},decode:->(raw){Marshal.load(raw)})
end
def ck(t);raise "bad railway role attestation" unless t;end
ck(mk.call(r,"b"*64).nil? && mk.call(r.merge("activation_permitted"=>true)).nil?)
w=mk.call(r)
ck(w && w[:digest]==r["journey_digest"])
live.each do |role,m|
  pin=w[:maps][role][:sha256]
  ck(w[:attest].call(m,role,pin) && !w[:attest].call(m,role,"a"*64))
  m.terrain_tags=[0,5,9]
  ck(!w[:attest].call(m,role,pin))
  m.terrain_tags=[0,5]
  x=m.events.values.first
  x.instance_variable_get(:@event)[1]="foreign page"
  ck(!w[:attest].call(m,role,pin))
end
blobs["Data/Map7099.rxdata"]+="mismatched"
ck(mk.call(r).nil?)
puts "MAPID_GALAR_G02_RAIL_COHORT_WITNESS_SOURCE_OK roles=4 accepts_changed_map=false mounted=false native=false"
