require "tmpdir"
require "fileutils"
require_relative "../scripts/regions/GalarOpeningLifecycleV2"
require_relative "../scripts/regions/GalarOpeningAssetWitness"
module RPG
  Map=Struct.new(:width,:height,:tileset_id,:data,:events,:encounter_list)
end
AtlasRole=Struct.new(:id,:tileset_name,:passages,:priorities,:terrain_tags)
EventDef=Struct.new(:name,:pages)
class Game_Map
  attr_reader :map_id,:width,:height,:tileset_id,:data,:events,:encounter_list,:passages,:priorities,:terrain_tags
  def initialize(id,raw,role)
    @map_id=id
    @width,@height,@tileset_id,@data,@encounter_list=raw.values_at(0,1,2,3,5)
    @passages,@priorities,@terrain_tags=role.values_at(2,3,4)
    @events=raw.events.to_h{|eid,e|[eid,Object.new.tap{|obj|obj.instance_variable_set(:@event,e)}]}
  end
end
def ck(ok);raise "opening source witness failed" unless ok;end
def sha(s);Digest::SHA256.hexdigest(s);end
events=BlueGalarOpeningLifecycleV2::EVENTS
w=BlueGalarOpeningAssetWitness
Dir.mktmpdir do |base|
  files={}
  raw={}
  write=->(name,bytes){
    path=File.join(base,name)
    FileUtils.mkdir_p(File.dirname(path))
    File.binwrite(path,bytes)
    files[name]=sha(bytes)
  }
  roles=[nil]
  events.each do |id,ids|
    slot=roles.size
    roles<<AtlasRole.new(slot,"QA_Galar_#{id}",[0,15],[0,1],[0,10])
    raw[id]=RPG::Map.new(30,26,slot,[id,1,0,10],ids.to_h{|id|[id,EventDef.new("event-#{id}",[1,2,3])]},[])
    write.call("Data/Map#{id}.rxdata",Marshal.dump(raw[id]))
    write.call("Graphics/Tilesets/QA_Galar_#{id}.png","signed atlas #{id}")
  end
  write.call("Data/Tilesets.rxdata",Marshal.dump(roles))
  dex=Array.new(35){[:PIKACHU]}+[(1..400).map{|i|:"SPECIES_#{i}"}]
  write.call("Data/regional_dexes.dat",Marshal.dump(dex))
  packed=files.dup.freeze
  open=-> {w.prepare(root:base,files:packed,events:events,decode:->(bytes){Marshal.load(bytes)})}
  witness=open.call
  ck(witness)
  id=7011
  name="Data/Map7011.rxdata"
  expected=packed.fetch(name)
  slot=raw[id].tileset_id
  game=Game_Map.new(id,raw[id],roles[slot])
  ck(witness.verify_role(:disk,:r01,id,expected)&&witness.verify_role(game,:r01,id,expected))
  map,role=witness.resolve_route_role(File.binread(File.join(base,name)),expected)
  ck(map.tileset_id==role.id&&map.events.keys.sort==events.fetch(id))
  ck(!witness.verify_role(game,:town,7001,packed.fetch("Data/Map7001.rxdata")))
  raw[id].events.fetch(7261).pages<<4
  ck(!witness.verify_live(game,expected))
  raw[id].events.fetch(7261).pages.pop
  roles[slot].terrain_tags[1]=0
  ck(!witness.verify_live(game,expected))
  roles[slot].terrain_tags[1]=10
  ck(witness.verify_live(game,expected))
  dex_pin=sha(dex[35].join("\n")+"\n")
  ck(witness.verify_dex(:galar,35,dex_pin,dex)&&!witness.verify_dex(:galar,31,dex_pin,dex))
  dex[0]=[:EEVEE]
  ck(!witness.verify_dex(:galar,35,dex_pin,dex))
  swapped=File.join(base,name)
  original=File.binread(swapped)
  File.binwrite(swapped,"foreign map")
  ck(!open.call)
  File.binwrite(swapped,original)
  ck(!witness.verify_role(:disk,:town,id,expected))
  atlas=File.join(base,"Graphics/Tilesets/QA_Galar_7011.png")
  File.binwrite(atlas,"bad byte")
  ck(!open.call)
  File.delete(atlas)
  File.symlink(File.join(base,"Graphics/Tilesets/QA_Galar_7001.png"),atlas)
  ck(!open.call)
end
puts "MAPID_GALAR_G01B_OPENING_ASSET_WITNESS_SOURCE_OK maps=9 atlas_per_role=true altered_event_and_role_refused=true native=false installer=false"
