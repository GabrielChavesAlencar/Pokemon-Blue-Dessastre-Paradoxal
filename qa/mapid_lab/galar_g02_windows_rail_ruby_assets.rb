# Validate the actual synthesized Windows bytes through Ruby Marshal readers.
# This is not Game.exe and never loads a player's profile.
require "digest"
require "json"

class Table
  def self._load(raw)
    dim,x,y,z,count=raw.unpack("V5")
    raise "invalid engine Table dimensions" unless dim.between?(1,3)&&count==x*y*z&&raw.bytesize==20+count*2
    obj=new
    obj.instance_variable_set(:@raw,raw.freeze)
    obj
  end
  def _dump(_level);@raw;end
end
module RPG
  class Map; attr_reader :width,:height,:tileset_id,:events,:data,:encounter_list; end
  class Tileset;attr_reader :id,:tileset_name,:passages,:priorities,:terrain_tags;end
  class Event
    attr_reader :id,:name,:x,:y,:pages
    class Page
      attr_reader :condition,:graphic,:list,:through,:trigger
      class Condition
        attr_reader :self_switch_valid,:self_switch_ch,:switch1_valid,:switch2_valid,:variable_valid
      end
      class Graphic;attr_reader :character_name;end
    end
  end
  class AudioFile;end
  class MapInfo;end
  class MoveRoute;end
  class MoveCommand;end
  class EventCommand;attr_reader :code;end
end
class Game_Map
  attr_reader :map_id,:width,:height,:tileset_id,:data,:encounter_list,:events,:passages,:priorities,:terrain_tags
  def initialize(id,body,tile)
    @map_id=id
    @width,@height,@tileset_id,@data,@encounter_list=body.width,body.height,body.tileset_id,body.data,body.encounter_list
    @passages,@priorities,@terrain_tags=tile.passages,tile.priorities,tile.terrain_tags
    @events=body.events.transform_values do |template|
      actor=Object.new
      actor.instance_variable_set(:@event,template)
      actor
    end
  end
end

require_relative "../../scripts/regions/GalarRailCohortWitness"
require_relative "../../scripts/regions/GalarStationLeonHost"
def ck(v,msg);raise msg unless v;end
base=File.realpath(ARGV.fetch(0))
ck(ENV["GITHUB_ACTIONS"]=="true"&&base.start_with?(File.realpath(ENV.fetch("RUNNER_TEMP"))+File::SEPARATOR),
   "expected exact hosted scratch")
hash=->(b){Digest::SHA256.hexdigest(b)}
read=->(p){
  f=File.join(base,p)
  ck(!File.symlink?(f)&&File.file?(f)&&File.realpath(f).start_with?(base+File::SEPARATOR),"bad candidate path")
  File.binread(f)
}
out=JSON.parse(read.call("receipt.json"))
ck(out["schema"]=="mapid-galar-g02-windows-rail-assembled-v1"&&!out["native"]&&!out["mounted"],"wrong rail output state")
paths=%w[Runtime/rail-cohort-receipt.json Data/Tilesets.rxdata Data/MapInfos.rxdata Runtime/wedgehurst_manifest.json]
paths.each{|p|ck(hash.call(read.call(p))==out["files"][p],"wrong candidate witness bytes: "+p)}
receipt=read.call(paths[0])
w=BlueGalarRailCohortWitness.prepare(receipt:receipt,receipt_sha:hash.call(receipt),read:read,decode:->(b){Marshal.load(b)})
ck(w,"actual Windows Ruby-decoded assets rejected")
tiles=Marshal.load(read.call(paths[1]))
idx=Marshal.load(read.call(paths[2]))
pages=0
w[:maps].each do |role,m|
  id=m[:id]
  ck(idx.key?(id),"registered role not present in actual MapInfos")
  blob=read.call("Data/Map#{id}.rxdata")
  native=Marshal.load(blob)
  map=Game_Map.new(id,native,tiles.fetch(native.tileset_id))
  pages+=native.events.values.sum{|e|e.pages.size}
  ck(w[:attest].call(map,role,m[:sha256]),"candidate runtime role digest differs")
  if role==:city
    e=map.events[2]
    ck(BlueGalarStationLeonHost.signed_page_shape?(e),"late Leon native-shaped page is not empty and through")
  end
end
ck(pages==11,"unexpected number of actual event pages")
puts "MAPID_GALAR_G02_RAIL_BUILT_RUBY_ASSETS_OK maps=4 event_pages=11 engine_launch=false"
