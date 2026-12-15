require "json"
require "digest"
require_relative "../paldea_campaign/paldea_habitat_runtime"
require_relative "../../scripts/battle_polish/RegionAtlas"
require_relative "../../scripts/battle_polish/PaldeaPokedexProjection"
Meta=Struct.new(:town_map_position,:hidden,:town_map_size,:id) do
  def has_flag?(_);hidden;end
  def name;"Map#{id}";end
end
module ARMSettings
  LinkPoiToMap={}.freeze
  SquareWidth=16
end
AtlasLandmarks=Struct.new(:point)
$game_switches=Hash.new(false)
Native=Struct.new(:map,:version,:types)
Map=Struct.new(:map_id,:width,:height) { def terrain_tag(*);Safe;end }
Player=Struct.new(:x,:y)
Global=Struct.new(:encounter_version,:surfing)
Tag=Struct.new(:id_number,:land_wild_encounters,:shows_grass_rustle,:deep_bush,:can_surf,:ice,:ledge)
Safe=Tag.new(241,true,false,false,false,false,false)
module GameData
  class Species
    Data=Struct.new(:species,:form)
    def self.try_get(id)
      return nil unless id
      row=id.to_s.match(/\A(.+?)(?:_(\d+))?\z/)
      Data.new(row[1].to_sym,row[2].to_i)
    end
    def self.exists?(id);!!try_get(id);end
    def self.get(id);try_get(id);end
  end
  class TerrainTag
    def self.get(id);Safe if id==241;end
  end
  class MapMetadata
    MAPS={}
    def self.try_get(id);MAPS[id];end
  end
  class Encounter
    BY_VERSION={}
    def self.each_of_version(v);BY_VERSION.fetch(v,[]).each { |row| yield row };end
  end
end
class PokemonEncounters
  def initialize;@encounter_tables={Land:[[1,:PIDGEY,1,1]]};@step_chances={Land:99};end
  def choose_wild_pokemon(method,_=1);@encounter_tables.fetch(method).first[1];end
  def seal;Marshal.dump([@encounter_tables,@step_chances]);end
end
module BlueMapIDLocalFly
  class << self
    attr_accessor :region
    def current_region;region;end
    def owner(mid); {8085=>"PALDEA",8082=>"PALDEA",8084=>"HOENN",799=>"HOENN"}[mid];end
  end
end
module BlueMapIDRegionalAtlas
  # Exact signed stand-ins for test only. No native Paldea atlas shipped.
  def self.position(mid,owner)
    GameData::MapMetadata.try_get(mid)&.town_map_position if local?(mid,owner)
  end
end
GameData::Encounter.singleton_class.prepend(BlueMapIDRegionalAtlas::ScopedEncounters)
GameData::MapMetadata.singleton_class.prepend(BlueMapIDRegionalAtlas::ScopedDexMetadata)
class SimulatedNativeDex
  prepend BlueMapIDRegionalAtlas::Dex
  def initialize(state)
    @blue_dex_atlas=state;@blue_dex_managed=true;@species=:VULPIX;@form=1
    @region=state.index;@mapWidth=320
    @mapdata=AtlasLandmarks.new([[5,7],[6,7],[8,7],[8,8],[5,8]].map { |x,y| [x,y,nil,nil,nil,nil,nil,(x==5 && y==7) ? 31 : nil] })
    $game_switches[31]=true
  end
  def choose(species,form);@species=species;@form=form;end
  def pbFindEncounter(types,species)
    types.any? { |_,slots| slots.any? { |slot| GameData::Species.get(slot[1]).species==species } }
  end
  def getEncounterMapAreas
    ids=[];methods={}
    GameData::Encounter.each_of_version($PokemonGlobal.encounter_version) do |enc|
      next unless pbFindEncounter(enc.types,@species)
      meta=GameData::MapMetadata.try_get(enc.map)
      next if !meta || meta.has_flag?("HideEncountersInPokedex")
      ids<<enc.map
      enc.types.each do |method,slots|
        next unless slots.any? { |slot| slot[1]==@species }
        (methods[method]||=[])<<enc.map
      end
    end
    [ids,methods]
  end
  def pbGetEncounterPoints
    if @initialSpecies != @species
      @initialLocData,@initialEncTypeData=getEncounterMapAreas
      @initialSpecies=@species
    end
    ids=[]
    GameData::Encounter.each_of_version($PokemonGlobal.encounter_version) do |enc|
      ids<<enc.map if @initialLocData.include?(enc.map) &&
        @initialEncTypeData.any? { |_,maps| maps.include?(enc.map) }
    end
    ids
  end
end

# Exact pinned native code for the three encounter readers only. No game boot.
native_arm=ENV["BLUE_NATIVE_ARM_QA"]
if native_arm
  source=File.binread(native_arm)
  git_blob=Digest::SHA1.hexdigest("blob #{source.bytesize}\0"+source)
  raise "wrong ARM source" unless git_blob=="b74686a93c6524b08ecde778db4019f601c93323"
  readers=source[/    def getEncounterMapAreas\n.*?(?=    # Called once when switching to Area Page)/m]
  raise "native reader boundaries changed" unless readers && readers.scan(/\bdef\s+\w+/).length==3
  SimulatedNativeDex.class_eval(readers,native_arm)
end
def read_points(scene)
  visible=scene.pbGetEncounterPoints
  return visible unless ENV["BLUE_NATIVE_ARM_QA"]
  ids={145=>8085,146=>8082,148=>8084,168=>799,165=>:unsigned_neighbor}
  visible.each_index.filter_map { |i| ids.fetch(i,i) if visible[i] }
end

def pool(id)
  BluePaldeaHabitat::EDITIONS.to_h do |ver|
    [ver,BluePaldeaHabitat::SEASONS.to_h { |pd| [pd,[[30,id,11,12]]] }]
  end
end
dir=ARGV.fetch(0)
plan=JSON.parse(File.read(File.join(dir,"Polar8085.json")))
actual=plan.fetch("maps").fetch(0)
raise unless actual["map_id"]==8085 && actual["habitats"].first.fetch("cells").length==9
digest=Digest::SHA256.file(File.join(dir,"Map8085.rxdata")).hexdigest
raise unless digest==actual["map_sha256"]
story=pool("ODDISH");story["violet"]["night"]=[[30,"PSYDUCK",11,12]]
# Synthetic story, water and cave cases; only Polar encounters above are real.
extra={"map_id"=>8082,"shape"=>[4,4],"map_sha256"=>"a"*64,"reserved"=>[[0,0]],"habitats"=>[
  {"method"=>"cave","step_chance"=>11,"cells"=>[[1,1]],"pools"=>story,"postgame_pools"=>pool("GEODUDE")},
  {"method"=>"water","step_chance"=>12,"cells"=>[[2,2]],"pools"=>pool("MAGIKARP")}]}
plan["maps"] += [extra,extra.merge("map_id"=>8084)]
edition,phase,postgame=:scarlet,:day,false
BluePaldeaHabitat.bind!(plan,terrain_number:241,edition:-> { edition },daypart:-> { phase },
  postgame:-> { postgame },map_digest:-> (mid) { mid==8085 ? digest : "a"*64 })
GameData::MapMetadata::MAPS.merge!(8085=>Meta.new([92,5,7],false,[1,"11"],8085),8082=>Meta.new([92,6,7],false,nil,8082),
  8084=>Meta.new([92,8,7],false,nil,8084),799=>Meta.new([5,8,7],false,nil,799))
native=GameData::Encounter::BY_VERSION
native[0]=[Native.new(8085,0,{Land:[[100,:VULPIX,3,3]],LandMorning:[[100,:VULPIX,3,3]],
  Water:[[100,:VULPIX_1,3,3]],CaveNight:[[100,:SANDSHREW_1,3,3]],OldRod:[[100,:MAGIKARP,3,3]]}),
  Native.new(8084,0,{Land:[[100,:GEODUDE,3,3]]}),Native.new(799,0,{Land:[[100,:RATTATA,3,3]]})]
native[1]=[Native.new(799,1,{Land:[[100,:PIDGEY,3,3]]})]
before=Marshal.dump(native)
BlueMapIDLocalFly.region="PALDEA"
$PokemonGlobal=Global.new(0,false)
$game_map=Map.new(8085,*actual["shape"])
$game_player=Player.new(*actual["habitats"].first["cells"].first)
enc=PokemonEncounters.new
quiet=enc.seal
scene=SimulatedNativeDex.new(BlueMapIDRegionalAtlas::State.new("PALDEA",8085,[92,5,7],92,nil,nil,[$game_map]))
checks=0
expect=-> (wanted,got) { checks+=1;raise "assertion #{checks}: #{wanted.inspect} != #{got.inspect}" unless wanted==got }
expect.call([],read_points(scene))
receipt=JSON.generate({"format"=>1,"points"=>[[8085,[92,5,7]],[8082,[92,6,7]],[8084,[92,8,7]]]})
begin
  BluePaldeaPokedexProjection.bind_points!(receipt,expected_sha256:"0"*64)
  raise "bad signature accepted"
rescue ArgumentError
  checks+=1
end
BluePaldeaPokedexProjection.bind_points!(receipt,expected_sha256:Digest::SHA256.hexdigest(receipt))
%i[morning day evening night].each do |pd|
  phase=pd
  {scarlet:[:VULPIX,:SANDSHREW],violet:[:SANDSHREW,:VULPIX]}.each do |ver,(yes,no)|
    edition=ver;scene.choose(yes,1)
    expect.call([8085],read_points(scene))
    expect.call([[8085],{Land:[8085]}],scene.getEncounterMapAreas)
    expect.call(:"#{yes}_1",enc.choose_wild_pokemon(:Land))
    scene.choose(yes,0)
    expect.call([],read_points(scene))
    scene.choose(no,1)
    expect.call([],read_points(scene))
  end
end
if ENV["BLUE_NATIVE_ARM_QA"]
  scene.choose(:SANDSHREW,1)
  $game_switches[31]=false
  expect.call([],read_points(scene))
  $game_switches[31]=true
  expect.call([8085],read_points(scene))
  expect.call([1,"11"],GameData::MapMetadata.try_get(8085).town_map_size)
end
scene.choose(:MAGIKARP,0)
expect.call([[8085,8082],{OldRod:[8085],Water:[8082]}],scene.getEncounterMapAreas)
expect.call([8085,8082],read_points(scene))
scene.choose(:PSYDUCK,0)
expect.call([[8082],{Cave:[8082]}],scene.getEncounterMapAreas)
phase=:day
expect.call([],read_points(scene))
scene.choose(:ODDISH,0)
expect.call([8082],read_points(scene))
postgame=true
expect.call([],read_points(scene))
scene.choose(:GEODUDE,0)
expect.call([8082],read_points(scene))
GameData::MapMetadata::MAPS[8082].town_map_position=[92,7,7]
expect.call([],scene.getEncounterMapAreas.first)
GameData::MapMetadata::MAPS[8082].town_map_position=[92,6,7]
GameData::MapMetadata::MAPS[8082].hidden=true
expect.call([],scene.getEncounterMapAreas.first)
scene.choose(:MAGIKARP,0)
edition=:unknown
expect.call([[8085],{OldRod:[8085]}],scene.getEncounterMapAreas)
expect.call(quiet,enc.seal)
expect.call(before,Marshal.dump(native))
rows=[];GameData::Encounter.each_of_version(0) { |row| rows<<row }
expect.call(true,rows.zip(native[0]).all? { |a,b| a.equal?(b) })
BlueMapIDLocalFly.region="HOENN"
$game_map=Map.new(799,4,4)
scene=SimulatedNativeDex.new(BlueMapIDRegionalAtlas::State.new("HOENN",799,[5,8,7],5,nil,nil,[$game_map]))
scene.choose(:RATTATA,0)
expect.call([[799],{Land:[799]}],scene.getEncounterMapAreas)
$PokemonGlobal.encounter_version=1
scene.choose(:PIDGEY,0)
expect.call([[799],{Land:[799]}],scene.getEncounterMapAreas)
puts "PALDEA_POKEDEX_POLAR_SOURCE_OK #{checks} assertions real_polar_manifest fixture_atlas_points no_install"
