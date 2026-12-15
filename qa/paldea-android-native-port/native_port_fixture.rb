# Lightweight runtime-model tests. No game, copied save or real Android files.
module RPG
  class Map
    attr_accessor :tileset_id
    attr_reader :width, :height
    def initialize(set,width,height)
      @tileset_id,@width,@height=set,width,height
    end
  end
end
Role=Struct.new(:id,:tileset_name)
module BluePocoDecadesGraphics
  def self.suffix_owned?(rows)
    rows.length == 280 && rows.last(12).map(&:tileset_name) == (268...280).map{|i| "Compact#{i}"}
  end
end
class Game_Map
  attr_reader :claimed,:native_role
  def setup(id)
    @map_id=id
    @map=load_data(format("Data/Map%03d.rxdata",id))
    @claimed=$data_tilesets[@map.tileset_id]
    raise "test case throws during engine setup" if Thread.current[:intentional_test_error]
    updateTileset
    :native_return
  end
  def updateTileset
    @native_role=$data_tilesets[@map.tileset_id]
  end
  def name
    "native name #{@map_id}"
  end
  private
  def load_data(path)
    raise "bad resource #{path}" unless $resources.key?(path)
    $reads << path
    $resources.fetch(path).dup
  end
end
module MapFactoryHelper
  def self.getMapDims(_id)
    [0,0]
  end
end
load File.join(__dir__, "payload/Data/blue-paldea-opening/NativePort.rb")
NATIVE=BluePocoPaldeaNative
def assert(test,message)
  raise message unless test
end
def stable(rows)
  rows.map { |item| item && [item.id,item.tileset_name] }
end
begin
  NATIVE.bind!(nil,"0"*64)
  raise "missing installation unexpectedly permitted"
rescue RuntimeError => e
  assert(e.message=="Paldea wrong install","wrong bind failure: #{e.message}")
end
assert(NATIVE::IDS.size==11,"incorrect Paldea map count")
assert(NATIVE::SLOT.values==((290...301).to_a),"virtual slot collides")
$resources={}
$reads=[]
NATIVE::DONOR.each do |id,slot|
  $resources[NATIVE::ROOT+"Map#{id}.rxdata"]=RPG::Map.new(slot,70+slot,35+slot)
end
$resources["Data/Map276.rxdata"]=RPG::Map.new(25,32,16)
$resources["Data/Map4000.rxdata"]=RPG::Map.new(261,18,13)
$resources["Data/Map9077.rxdata"]=RPG::Map.new(268,48,40)
$resources["Data/Map8099.rxdata"]=RPG::Map.new(25,16,16)
NATIVE.instance_variable_set(:@data,NATIVE::IDS.to_h do |id|
  fp=NATIVE::ROOT+"Map#{id}.rxdata"
  record=$resources.fetch(fp)
  [id,{file:fp,dims:[record.width,record.height],name:"Paldea #{id}",set:Role.new(NATIVE::SLOT.fetch(id),"Paldea#{id}")}.freeze]
end.freeze)
NATIVE.instance_variable_set(:@ready,true)
Game_Map.prepend(NATIVE::Engine)
MapFactoryHelper.singleton_class.prepend(NATIVE::FactoryGeometry)
starts=[]
stock=(0...261).map {|i| Role.new(i,i==213 ? "BlueLab_UnovaOpening" : "Stock#{i}")}
unova=stock+(261...268).map {|i| Role.new(i,"Unova#{i}")}
decades=unova+(268...280).map {|i| Role.new(i,"Compact#{i}")}
[stock,unova,decades].each do |prefix|
  $data_tilesets=prefix
  before=stable(prefix)
  NATIVE::IDS.each do |id|
    map=Game_Map.new
    assert(map.setup(id)==:native_return,"engine result changed")
    assert(map.claimed.id==NATIVE::SLOT.fetch(id),"wrong scoped role")
    assert(map.native_role==map.claimed,"updateTileset failed nested scope")
    assert(map.updateTileset==map.claimed,"updateTileset failed independent scope")
    assert(MapFactoryHelper.getMapDims(id)==NATIVE.dimensions(id),"alternate dimensions missing")
    dims=MapFactoryHelper.getMapDims(id); dims[0]=-1
    assert(MapFactoryHelper.getMapDims(id)[0]>0,"mutable dimensions")
    assert(map.name=="Paldea #{id}","name not scoped to incoming map")
    assert(prefix[NATIVE::SLOT.fetch(id)].nil?,"virtual role leaked outside scope")
    assert($resources[NATIVE::ROOT+"Map#{id}.rxdata"].tileset_id==NATIVE::DONOR.fetch(id),"raw donor mutated")
  end
  assert(prefix.equal?($data_tilesets) && stable(prefix)==before,"shared native prefix changed")
  assert(prefix.length==before.length,"Unova/Decades exact length gate changed")
  assert(prefix[213,1]==before[213,1].map {|id,name| Role.new(id,name)},"normal slice changed")
  assert(MapFactoryHelper.getMapDims(8099)==[0,0],"non-owned Paldea ID intercepted")
  assert(Game_Map.new.tap{|map|map.setup(8099)}.name=="native name 8099","foreign verified name not delegated")
  assert(Game_Map.new.tap{|map|map.setup(276)}.claimed==prefix[25],"Kanto delegation broken")
  if prefix.length >= 268
    assert(Game_Map.new.tap{|map|map.setup(4000)}.claimed==prefix[261],"Unova delegation broken")
  end
  if prefix.length == 280
    assert(Game_Map.new.tap{|map|map.setup(9077)}.claimed==prefix[268],"Decades delegation broken")
  end
  Thread.current[:intentional_test_error]=true
  begin
    Game_Map.new.setup(8000)
    raise "inner error test didn't fire"
  rescue RuntimeError=>e
    assert(e.message=="test case throws during engine setup","unexpected exception")
  ensure
    Thread.current[:intentional_test_error]=nil
  end
  assert(Thread.current[NATIVE::THREAD_SCOPE].nil? && prefix[NATIVE::SLOT.fetch(8000)].nil?,"scope leaked after exception")
end
bad=stock+[Role.new(261,"Unpinned")]
$data_tilesets=bad
begin
  Game_Map.new.setup(8000)
  raise "unknown registry accepted"
rescue RuntimeError=>e
  assert(e.message=="Paldea incompatible native tileset registry","unknown length didn't fail closed")
end
assert($data_tilesets.equal?(bad),"unknown stock table was overwritten")
assert($reads.grep(%r{\AData/Map80}).uniq==["Data/Map8099.rxdata"],"unexpected search root")
puts "PASS: 11 owned maps x3 canonical registry sizes; unchanged Unova/Decades gates; native delegation, dimension copies, unwinding and unknown base refusal."
