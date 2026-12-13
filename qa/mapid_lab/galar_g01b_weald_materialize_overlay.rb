# Serialize the pinned, reviewed Weald page blueprint. No game boot, globals
# or save roots. The small RPGXP layout types are file IO only.
require "digest"
require "json"
class Table
  def self._load(raw); allocate.tap{|v|v.instance_variable_set(:@raw,raw)}; end
  def _dump(_); @raw; end
  def zsize; @raw.byteslice(12,4).unpack1("V"); end
  def [](x,y=0,z=0)
    _,w,h,_=@raw.byteslice(0,16).unpack("V4")
    @raw.byteslice(20+2*(z*w*h+y*w+x),2).unpack1("v")
  end
end
module RPG
  class AudioFile; end
  class Tileset; attr_reader :tileset_name,:passages,:terrain_tags; end
  class Map; attr_reader :width,:height,:events,:encounter_list,:tileset_id,:data; end
  class MoveCommand
    def initialize; @code=0; @parameters=[]; end
  end
  class MoveRoute
    def initialize
      @repeat=true; @skippable=false; @list=[MoveCommand.new]
    end
  end
  class EventCommand
    attr_reader :code,:indent,:parameters
    def initialize(code,indent,parameters); @code,@indent,@parameters=code,indent,parameters;end
  end
  class Event
    attr_accessor :id,:name,:x,:y,:pages
    def initialize(x,y); @id=0;@name="";@x=x;@y=y;@pages=[Page.new];end
    class Page
      attr_accessor :trigger,:through,:graphic,:list,:condition
      def initialize
        @condition=Condition.new;@graphic=Graphic.new;@move_route=MoveRoute.new
        @move_type=0;@move_speed=3;@move_frequency=3;@walk_anime=true;@step_anime=false
        @direction_fix=false;@through=false;@always_on_top=false;@trigger=0;@list=[EventCommand.new(0,0,[])]
      end
      class Condition
        attr_accessor :self_switch_valid,:self_switch_ch
        def initialize
          @switch1_valid=false;@switch2_valid=false;@variable_valid=false;@self_switch_valid=false
          @switch1_id=1;@switch2_id=1;@variable_id=1;@variable_value=0;@self_switch_ch="A"
        end
      end
      class Graphic
        attr_accessor :character_name,:direction
        def initialize
          @tile_id=0;@character_name="";@character_hue=0;@direction=2;@pattern=0;@opacity=255;@blend_type=0
        end
      end
    end
  end
end

def require_identity(path,hash)
  src=File.binread(path)
  raise "wrong historical source #{File.basename(path)}" unless
    Digest::SHA1.hexdigest("blob #{src.bytesize}\0"+src)==hash
  src
end
def need(ok,msg);raise msg unless ok;end
data,cast,chapter,receipt=ARGV
load chapter+"/scripts/regions/GalarWealdChapter.rb" if require_identity(chapter+"/scripts/regions/GalarWealdChapter.rb","d737b580fe6b2878330698d64adea75807120361")
source=chapter+"/qa/mapid_lab/galar_weald_v2_event_blueprint.rb"
src=require_identity(source,"3d7d959d8521fd6b2bd6e79955f0c37fc9ad9640")
# Match the two exact string duplication ports from the green Windows host.
["Mãe: Leve estas cinco Poké Bolas na viagem.","Sua mochila está cheia. Volte quando tiver espaço."].each do |line|
  token='pbMessage(_INTL("'+line+'"))'
  quoted=token.b
  need(src.scan(quoted).size==1,"old chapter text variant")
  src=src.sub(quoted,quoted[0...-1]+".dup)")
end
eval(src.force_encoding("UTF-8"),TOPLEVEL_BINDING,source)
c=BlueGalarWealdChapter
expected={7000=>[1,2,3,7022],7021=>[1],7022=>[7022]}
final={7000=>[1,2,3,7022,7210],7021=>[1,7208],7022=>[7022,7201,7202,7203,7204,7205,7206,7207,7211,7212]}
roots=expected.keys.to_h{|id|[id,File.join(data,"Map#{id}.rxdata")]}
raw=roots.transform_values{|p|Marshal.load(File.binread(p))}
roles=Marshal.load(File.binread(File.join(data,"Tilesets.rxdata")))
need(raw.all?{|id,map|map.events.keys.sort==expected[id]&&map.encounter_list.empty?},"unexpected pre-existing chapter page")
layout=raw.transform_values{|m|Marshal.dump(m.data)}
passage=->(id,x,y) do
  m=raw.fetch(id)
  r=roles.fetch(m.tileset_id)
  tiles=(0...m.data.zsize).map{|z|m.data[x,y,z]}.reject(&:zero?)
  next nil if tiles.empty?
  next :sealed if tiles.all?{|t|(r.passages[t]&15)==15}
  :dry if tiles.all?{|t|(r.passages[t]&15)!=15&&r.terrain_tags[t]!=10}
end
attest=->(id,m,revision){revision==c::REVISION&&layout[id]==Marshal.dump(m.data)}
out=BlueGalarWealdEventBlueprint.build(raw,donor_root:cast,verify_map:attest,passable_role:passage)
hashes={}
out.each do |id,map|
  need(map.events.keys.sort==final[id]&&attest.call(id,map,c::REVISION)&&map.encounter_list.empty?,
        "compiled chapter changed approved map or event inventory")
  need((expected[id]-[7022]).all?{|eid|Marshal.dump(map.events[eid])==Marshal.dump(raw[id].events[eid])},
        "overwrote a signed unrelated page")
  dest=roots.fetch(id)
  bytes=Marshal.dump(map)
  File.binwrite(dest,bytes)
  hashes[id]=Digest::SHA256.hexdigest(bytes)
end
File.write(receipt,JSON.generate({"maps"=>hashes,"events"=>final,"cast_verified"=>true,"native"=>false}))
puts "MAPID_GALAR_G01B_WEALD_BLUEPRINT_SERIALIZED_OK maps=3 save_writes=0 native=false"
