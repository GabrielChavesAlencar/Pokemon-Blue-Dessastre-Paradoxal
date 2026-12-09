# Tests only the exact stock opening file selection in both disposable profiles.
require "digest"
require "json"
require "fileutils"
require "tmpdir"

module RPG
  class Map
    attr_reader :events
  end
  class AudioFile; end
  class Event
    attr_reader :id,:x,:y,:pages
    class Page
      attr_reader :list,:trigger
      class Condition; end
      class Graphic; end
    end
  end
  class EventCommand
    attr_reader :code,:parameters
  end
  class MoveRoute; end
  class MoveCommand; end
end
class Table
  def self._load(data)
    instance=allocate
    instance.instance_variable_set(:@raw,data)
    instance
  end
  def _dump(_level); @raw; end
end

def load_data(file)
  Marshal.load(File.binread(file))
end
def need(value,name)
  raise name unless value
end
def digest(file)
  Digest::SHA256.file(file).hexdigest
end
def event_to(map,id)
  hits=map.events.values.flat_map(&:pages).flat_map(&:list).select do |cmd|
    cmd.code==201 && cmd.parameters[1]==id
  end
  need(hits.size==1,"missing unique native-shaped transfer")
  hits.first.parameters
end

source,profile=ARGV
require source
root=Dir.pwd
expected=JSON.parse(File.read("proof.json"))
p="Data/Map5008.rxdata"
late="later-map5008.rxdata"
cfg="opening/config.dat"
method=BlueMapIDCompileGeography.method(:mount_kalos)
need(method.source_location.first==source,"not stock loader")
attachments=File.binread(late)
# Negative: an event-only patch against primary data before opening selection is not admitted.
Dir.mktmpdir("kalos-preoccupied-",root) do |dir|
  FileUtils.cp_r("Data",dir)
  FileUtils.cp_r("opening",dir)
  Dir.chdir(dir) do
    File.binwrite(p,attachments)
    rejected=false
    begin
      method.call("opening")
    rescue RuntimeError => e
      raise unless e.message.include?("already has events: 5008")
      rejected=true
    end
    need(rejected,"primary with event unexpectedly admitted")
  end
end
# Negative: geometry-only data written to the original primary does not survive stock selection.
map=load_data(p)
need(map.events.empty? && digest(p)==expected.fetch("base"),"wrong owned direct primary")
map.instance_variable_set(:@test_shadow_marker,true)
File.binwrite(p,Marshal.dump(map))
need(load_data(p).instance_variable_get(:@test_shadow_marker),"negative is not observable")
before_index=digest("Data/MapInfos.rxdata")
before_palette=digest("Data/Tilesets.rxdata")
opened=method.call("opening")
need(opened.fetch("doors").size==20 && opened.fetch("ids")==(5000..5010).to_a,"wrong opening config")
need(digest(cfg)==expected.fetch("cfg") && digest(p)==expected.fetch("opening"),"effective file selection differs")
prior=load_data(p)
need(!prior.instance_variable_defined?(:@test_shadow_marker) && prior.events.keys.sort==[1,2,3],
     "stock overlay selection does not preserve the three events")
need(event_to(prior,5007)==expected.fetch("return_route3"),"R03 return lost before later proof")
# A later candidate is applied only to exact effective opening bytes, never to the primary preimage.
need(digest(late)==expected.fetch("qualified"),"later proof fingerprint changed")
File.binwrite(p,attachments)
result=load_data(p)
need(result.events.keys.sort==[1,2,3,4] && event_to(result,5007)==expected.fetch("return_route3"),
     "later attachment regresses opening")
need(event_to(result,5109)==[0,5109,15,54,8,0],"new transfer destination differs")
gate=result.events.fetch(4)
need([gate.x,gate.y]==[15,0] && gate.pages.size==1 && gate.pages.first.trigger==1,"invalid player-touch gate")
need(gate.pages.first.list.first.code==111 &&
     gate.pages.first.list.first.parameters==[12,"BlueKalosPostViola.r04_open?"],"Viola check lost")
need(before_index==digest("Data/MapInfos.rxdata") && before_palette==digest("Data/Tilesets.rxdata") &&
     digest(cfg)==expected.fetch("cfg"),"shared index, tilesets or stock config changed")
puts "KALOS_SANTALUNE_STOCK_SELECTION_TESTED #{profile}"
