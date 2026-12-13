require_relative "../scripts/regions/GalarOpeningLifecycleV2"
require_relative "../scripts/regions/GalarWealdOpeningPortV2"
module EventHandlers;end
class PokemonGlobalMetadata;end
def pbStartOver; raise "must not start a game";end
module BlueGalarWealdDoor;end
module BlueGalarWealdBattleRuntime;end
module BlueGalarWealdNativeRecovery
  def self.bind!(verified_home:);$checks<<verified_home;end
end
module BlueGalarWealdChapter
  RETURN="galar.story.initial-weald-return.v1".freeze
  MOM="galar.story.post-weald-mom-balls.v1".freeze
  REVISION="approved-fixture".freeze
  def self.attach!(revision:,verify_map:,appearance:,recover_at:,scope_ready:)
    raise unless revision==REVISION
    $checks<<scope_ready
    $checks<<verify_map
  end
  def self.read_weald(meta);meta.instance_variable_get(:@rescue);end
  def self.read_mom(meta);meta.instance_variable_get(:@gift);end
end
OpeningEventFixture=Struct.new(:x,:y)
class OpeningMapFixture
  attr_reader :map_id,:width,:height,:events,:encounter_list,:tileset_id,:data
  def initialize(id,w,h,slot)
    @map_id,@width,@height,@tileset_id=id,w,h,slot
    @events=BlueGalarOpeningLifecycleV2::EVENTS[id].to_h{|eid|[eid,OpeningEventFixture.new(1,2)]}
    @encounter_list=[]
    @data=OpeningTableFixture.new
  end
end
class OpeningTableFixture
  def zsize;3;end
  def [](*);4;end
end
def ck(v);raise "wrong Weald boot, save owner or Mom fence" unless v; end
port=BlueGalarWealdOpeningPortV2
cat=[]
maps={}
port::MAPS.each do |id,(w,h,label)|
  slot=cat.size
  cat<<Struct.new(:tileset_name,:passages,:terrain_tags).new(label,[0]*10,[0]*10)
  maps[id]=OpeningMapFixture.new(id,w,h,slot)
end
pins=maps.keys.map{|id|"Data/Map#{id}.rxdata"}+["Data/Tilesets.rxdata"]
files=pins.to_h{|p|[p,"pinned-"+p]}
manifest={"files"=>files,"maps"=>BlueGalarOpeningLifecycleV2::EVENTS.transform_keys(&:to_s)}
$checks=[]
gate=false
verify=->(path,pin) do
  next nil unless pin==files[path]
  path.end_with?("Tilesets.rxdata") ? cat : maps[Integer(path[/\d+/])]
end
call=->(load_fn){port.bind!(manifest:manifest,outer_ready:-> { gate },verified_load:load_fn,
    verify_live:->(m,plane,pin){m.map_id==7000&&Marshal.dump(m.data)==plane&&pin==files["Data/Map7000.rxdata"]},
    appearance_role:->(_){:ZACIAN})}
ck(!call.call(->(*_){nil})&&$checks.empty?)
ck(call.call(verify)&&$checks.size==3&&$checks[0].call==false&&$checks[1].call==false)
ck(!$checks[2].call(maps[7000],BlueGalarWealdChapter::REVISION))
gate=true
ck($checks[0].call&&$checks[1].call&&$checks[2].call(maps[7000],BlueGalarWealdChapter::REVISION))
$PokemonGlobal=Object.new
row={schema:1,owner_id:37,starter_personal_id:71}
rescue_proof=row.merge(milestone:BlueGalarWealdChapter::RETURN)
$PokemonGlobal.instance_variable_set(:@rescue,rescue_proof)
ck(port.after_mom($PokemonGlobal).nil?)
$PokemonGlobal.instance_variable_set(:@gift,row.merge(milestone:BlueGalarWealdChapter::MOM,owner_id:1))
ck(port.after_mom($PokemonGlobal).nil?)
$PokemonGlobal.instance_variable_set(:@gift,row.merge(milestone:BlueGalarWealdChapter::MOM))
snap=Marshal.dump($PokemonGlobal)
ck(port.after_mom($PokemonGlobal)==rescue_proof&&port.after_mom(Object.new).nil?&&!call.call(verify)&&
   Marshal.dump($PokemonGlobal)==snap)
puts "MAPID_GALAR_G01B_WEALD_RUNTIME_MOM_FENCE_OK pre_mom_denied=true owner_checked=true native=false"
