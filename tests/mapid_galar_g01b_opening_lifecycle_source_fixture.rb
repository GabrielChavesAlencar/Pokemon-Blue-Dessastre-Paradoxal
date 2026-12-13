require "json"
require "digest"
require "tmpdir"
require "fileutils"
require_relative "../scripts/regions/GalarApprovedOpening"
require_relative "../scripts/regions/GalarOpeningLifecycleV2"

module EventHandlers
  @calls=[]
  def self.add(key,name,callback); @calls<<[key,name,callback];end
  def self.ids; @calls.map{|(_,id,_)|id};end
end
module RegionFixture
  def self.galar_spawn; [:legacy];end
  def self.begin_galar_opening!; :legacy_start;end
  def self.mark_new(value); @new_game=value;end
  singleton_class.prepend(BlueGalarOpeningLifecycleV2::RegionStartBridge)
end
def ck(ok);raise "unexpected activation or save mutation" unless ok;end
r=BlueGalarOpeningLifecycleV2
opening=BlueGalarApprovedOpening
mode=ARGV.fetch(0)
hash=->(raw){Digest::SHA256.hexdigest(raw)}
$game_map=Struct.new(:map_id).new(7021)
$game_player=Struct.new(:x,:y).new(7,7)
$player=Struct.new(:party,:id).new([],461)
$PokemonGlobal=Object.new
saved={schema:1,owner_id:461,phase: :outbound,starter:nil}.freeze
$PokemonGlobal.instance_variable_set(opening::STATE_IVAR,saved)
before=Marshal.dump($PokemonGlobal)
calls=[]
gates=[]
available=true
Dir.mktmpdir do |base|
  files=(r::CORE+r::EXTRA_DONOR).to_h do |p|
    dest=File.join(base,p)
    FileUtils.mkdir_p(File.dirname(dest))
    File.binwrite(dest,p)
    [p,hash.call(p)]
  end
  m={"files"=>files,"maps"=>r::EVENTS.transform_keys(&:to_s),"schema"=>r::SCHEMA,"spawn"=>r::START}
  body=JSON.generate(m)
  pinned=hash.call(body)
  boot=->(a,b){r.boot!(root:base,manifest:a,pin:b,digest:hash,
    role_probe:->(dir,cfg,inventory){calls<<:probe;dir==File.realpath(base)&&cfg["maps"]==inventory.transform_keys(&:to_s)},
    mount_weald:->(_path,_cfg,gate){calls<<:weald;gates<<gate;!gate.call},
    mount_wedgehurst:->(_path,_cfg,gate){calls<<:wedgehurst;gates<<gate;!gate.call&&mode!="failed"},
    runtime_ready:-> { available })}
  ck(RegionFixture.galar_spawn==[:legacy]&&calls.empty?&&EventHandlers.ids.empty?)
  ck(!boot.call(body,"0"*64)&&calls.empty?)
  tampered=File.join(base,"Data/Map7022.rxdata")
  File.binwrite(tampered,"wrong")
  ck(!boot.call(body,pinned)&&calls.empty?)
  File.binwrite(tampered,"Data/Map7022.rxdata")
  answer=boot.call(body,pinned)
  ck(calls==[:probe,:weald,:wedgehurst]&&Marshal.dump($PokemonGlobal)==before)
  if mode=="failed"
    ck(!answer&&r.preview_spawn.nil?&&RegionFixture.galar_spawn.nil?&&gates.none?(&:call))
    ck(EventHandlers.ids.empty?&&!boot.call(body,pinned)&&opening.phase.nil?)
    ck(!RegionFixture.begin_galar_opening!)
    puts "MAPID_GALAR_G01B_LIFECYCLE_FAILED_CLOSED_OK gameplay=false"
  else
    ck(answer&&RegionFixture.galar_spawn==[7021,7,7]&&gates.all?(&:call))
    ck(opening.phase==:outbound&&EventHandlers.ids.sort==[:blue_galar_b01_arrive,:blue_galar_b01_depart])
    ck(!RegionFixture.begin_galar_opening!&&Marshal.dump($PokemonGlobal)==before)
    available=false
    ck(RegionFixture.galar_spawn.nil?&&opening.phase.nil?)
    available=true
    $PokemonGlobal=Object.new
    ck(!RegionFixture.begin_galar_opening!&&opening.phase.nil?)
    RegionFixture.mark_new(true)
    ck(RegionFixture.begin_galar_opening!&&opening.phase==:opening)
    ck(!RegionFixture.begin_galar_opening!)
    puts "MAPID_GALAR_G01B_COLD_BOOT_LIFECYCLE_SOURCE_OK carry_saved_phase=true new_game_only=true gameplay=false"
  end
end
