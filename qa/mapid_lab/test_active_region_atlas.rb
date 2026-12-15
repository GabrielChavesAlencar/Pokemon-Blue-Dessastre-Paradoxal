require "minitest/autorun"
unless ENV["BLUE_REAL_FLY_QA"]
module BlueMapIDLocalFly
  class << self;attr_accessor :owners,:region,:visited,:leased;end
  def self.owner(id);owners[id];end
  def self.current_region
    region if $game_map && owner($game_map.map_id)==region
  end
  def self.visible(point); owner(point[0])==current_region && visited.include?(point); end
  def self.selection(point);self.leased=point if visible(point);end
  def self.invalidate;self.leased=nil;end
end
else
  require ENV.fetch("BLUE_REAL_FLY_QA")
  module BlueRegionData
    REGISTRY={"regions"=>%w[KANTO JOHTO KALOS PALDEA].to_h { |r| [r,{}] }}
  end
  module BlueRegions
    def self.snapshot; $story_atlas_state;end
  end
  FakeTravelGlobal=Struct.new(:visitedMaps)
end
module ARMSettings
  UseRegionConnecting=true
end
Meta=Struct.new(:town_map_position,:town_map_size)
Parent=Struct.new(:parent_id)
class Game_Map
  attr_reader :map_id
  def initialize(id);@map_id=id;end
  def metadata;GameData::MapMetadata.try_get(map_id);end
end
Town=Struct.new(:id,:real_name,:filename,:point) do
  def name;real_name;end
end
module GameData
  class TownMap
    class << self;attr_accessor :data;end
    def self.each(&block);data.values.each(&block);end
    def self.try_get(id);data[id];end
    def self.get(id);data.fetch(id);end
  end
  class MapMetadata
    class << self;attr_accessor :data;end
    def self.try_get(id);data[id];end
  end
  class Encounter
    Row=Struct.new(:map)
    def self.each_of_version(_);[340,509,700,5004].each { |mid| yield Row.new(mid) };end
  end
end
def load_data(_);$parents;end
def pbResolveBitmap(path);$images.include?(path) ? path : nil;end
def pbMessage(text);$notices<<text;end
def _INTL(text);text;end
class Bitmap
  attr_reader :w,:h
  def initialize(w,h);@w=w;@h=h;end
  def dispose;@disposed=true;end
  def disposed?;@disposed;end
end
class IconSprite
  attr_accessor :bitmap
  attr_reader :used
  def setBitmap(name);$bitmaps<<name;@used=name;end
end
class PokemonRegionMap_Scene
  attr_reader :native_starts,:native_ends,:region,:choices,:displayed,:confirmations
  attr_accessor :expected_spot,:travel_during,:map_data_fixture
  def initialize(region=-1);@region=region;@native_starts=0;@native_ends=0;end
  def getMapObject;end
  def pbStartScene(_=false,_fly=false)
    @native_starts+=1
    getPlayerPosition
    @choices=getAvailableRegions
    @displayed=getTimeOfDay
    true
  end
  def switchRegionMap;@region=81;end
  def changeRegionOnMapPosition;@region=82;end
  def getFlyIconPositions;end
  def pbGetHealingSpot(*);expected_spot;end
  def getFlyLocationAndConfirm
    @confirmations=(@confirmations || 0)+1
    @healspot=@expected_spot
    true
  end
  def getFlyLocations
    [{flyspot:{map:340,x:10,y:10}},{flyspot:{map:5004,x:11,y:10}}]
  end
  def pbMapScene
    travel_during.call if travel_during
    pbUpdate
    getFlyLocationAndConfirm ? @healspot : nil
  end
  def pbUpdate;end
  def pbEndScene;@native_ends+=1;end
end
class PokemonPokedexInfo_Scene
  attr_reader :native_args,:drawn_atlas,:tested_points,:neutral,:viewfile
  def pbStartScene(dex,index,region)
    @native_args=[dex,index,region]
    @mapdata=GameData::TownMap.get(region)
    @sprites={"areamap"=>IconSprite.new}
    @sprites["areamap"].setBitmap("Graphics/UI/Town Map/#{@mapdata.filename}")
    @neutral=@sprites["areamap"].bitmap
    @viewfile=@sprites["areamap"].used
  end
  def getEncounterMapAreas
    ids=[];GameData::Encounter.each_of_version(0) { |a| ids<<a.map }; [ids,{Land:ids}]
  end
  def pbGetEncounterPoints
    @tested_points=[];GameData::Encounter.each_of_version(0) { |a| @tested_points<<a.map }; @tested_points
  end
  def switchAreaRegion;@native_args[-1]=999;end
  def pbEndScene;end
end
module BlueHabitat
  def self.areas;[340,509,700,5004].map { |x| {map:x} };end
  def self.open_area(row);row;end
end
module BlueHabitatMap
  class Scene
    def initialize(mid,point,player,data);@result=[mid,point,player,data.asset];end
    def run;@result;end
  end
end
require_relative "../../scripts/battle_polish/RegionAtlas"
PokemonRegionMap_Scene.prepend(BlueMapIDLocalFly::RegionScene) if ENV["BLUE_REAL_FLY_QA"]
BlueMapIDRegionalAtlas.install
A=BlueMapIDRegionalAtlas
class RegionalAtlasTest < Minitest::Test
  def setup
    owners={340=>"KANTO",341=>"KANTO",509=>"KANTO",700=>"JOHTO",5004=>"KALOS",8002=>"PALDEA"}
    spots=[[340,10,10],[5004,11,10],[700,3,3]]
    if ENV["BLUE_REAL_FLY_QA"]
      data={"owners"=>owners.to_a,"spots"=>spots.map { |spot| [owners.fetch(spot[0]),spot] }}
      auth=BlueMapIDLocalFly::Authority.new(data,BlueRegionData::REGISTRY.fetch("regions"))
      BlueMapIDLocalFly.instance_variable_set(:@authority,auth)
      $PokemonGlobal=FakeTravelGlobal.new({340=>true,5004=>true,700=>true})
      $game_temp=Object.new
      BlueMapIDLocalFly.invalidate
    else
      BlueMapIDLocalFly.owners=owners
      BlueMapIDLocalFly.visited=spots
      BlueMapIDLocalFly.leased=nil
    end
    $notices=[];$bitmaps=[]
    $images=["Graphics/UI/Town Map/Regions/kanto.png","Graphics/UI/Town Map/Regions/johto.png",
       "Graphics/UI/Town Map/Regions/kalos.png","Graphics/UI/Town Map/Regions/mapRegion0.png"]
    $parents={341=>Parent.new(340),509=>Parent.new(5004)}
    GameData::TownMap.data={0=>Town.new(0,"Beatha","mapRegion0.png",[]),38=>Town.new(38,"Kanto","kanto.png",[]),
      39=>Town.new(39,"Johto","johto.png",[]),51=>Town.new(51,"Kalos","kalos.png",[]),
      72=>Town.new(72,"Paldea","paldea-missing.png",[])}
    @index=GameData::TownMap.data.dup
    GameData::MapMetadata.data={340=>Meta.new([38,4,5]),700=>Meta.new([39,1,2]),
      5004=>Meta.new([51,4,5]),8002=>Meta.new([72,12,10])}
    travel(340,"KANTO")
  end
  def travel(mid,owner)
    $game_map=Game_Map.new(mid)
    if ENV["BLUE_REAL_FLY_QA"]
      prior=$story_atlas_state && $story_atlas_state["travel_history"] || []
      $story_atlas_state={"current"=>owner,"travel_history"=>prior+[[mid,owner]]}
    else
      BlueMapIDLocalFly.region=owner
    end
  end
  def selected(point)
    ENV["BLUE_REAL_FLY_QA"] ? BlueMapIDLocalFly.permitted?(point) : BlueMapIDLocalFly.leased==point
  end
  def test_fly_returns_canonical_lease_and_invalidates_old_session
    t=PokemonRegionMap_Scene.new(51)
    assert t.pbStartScene(false,true)
    t.expected_spot=[340,10,10,99]
    assert_equal [340,10,10,99],t.pbGetHealingSpot(4,5)
    assert_equal [340,10,10],t.pbMapScene
    assert selected([340,10,10])
    refute selected([340,10,10,99])
    if ENV["BLUE_REAL_FLY_QA"]
      $game_temp=Object.new
    else
      $game_map=Game_Map.new(340)
    end
    assert_nil t.pbMapScene
    refute selected([340,10,10])
    t.pbEndScene
  end
  def test_town_and_fly_own_single_atlas_and_close_on_travel
    t=PokemonRegionMap_Scene.new(51)
    assert t.pbStartScene(false,true)
    assert_equal 38,t.region
    assert_equal [["Kanto",38]],t.choices
    assert_equal "Graphics/UI/Town Map/Regions/kanto.png",t.displayed
    t.switchRegionMap;t.changeRegionOnMapPosition
    assert_equal 38,t.region
    assert_equal [340],t.getFlyLocations.map { |r| r[:flyspot][:map] }
    t.expected_spot=[5004,11,10,38]
    refute t.getFlyLocationAndConfirm
    assert_nil t.confirmations
    refute selected([340,10,10])
    t.expected_spot=[340,10,10,38]
    assert t.getFlyLocationAndConfirm
    assert selected([340,10,10])
    t.travel_during=-> {travel(5004,"KALOS")}
    assert_nil t.pbMapScene
    refute selected([340,10,10])
    t.pbEndScene
    assert_equal 1,t.native_ends
    assert t.pbStartScene(false,true)
    assert_equal [["Kalos",51]],t.choices
    assert_equal [5004],t.getFlyLocations.map { |r| r[:flyspot][:map] }
  end
  def test_same_owner_parent_and_no_cross_region_inheritance_or_forged_image
    travel(341,"KANTO")
    assert_equal [38,4,5],A.position(341,"KANTO")
    assert_nil A.position(509,"KANTO")
    assert BlueHabitatMap.open(340)
    assert_equal 1,BlueHabitatMap.current_index([{map:700},{map:340}],341)
    assert_equal [340,509],BlueHabitat.areas.map { |a| a[:map] }
    assert_equal :back,BlueHabitat.open_area(map:700)
    assert_nil BlueHabitatMap.open(5004)
    GameData::TownMap.data[51].filename="kanto.png"
    assert_nil A.build(method(:pbResolveBitmap))
    refute_empty $notices
  end
  def test_missing_atlas_draws_no_other_region_and_preserves_dex_index
    travel(8002,"PALDEA")
    t=PokemonRegionMap_Scene.new(0)
    refute t.pbStartScene(false,true)
    assert_equal 0,t.native_starts
    assert_nil t.pbMapScene
    t.pbEndScene
    assert_equal 0,t.native_ends
    d=PokemonPokedexInfo_Scene.new
    species=[:PIKACHU,:BULBASAUR]
    d.pbStartScene(species,1,0)
    assert_same species,d.native_args[0]
    assert_equal 1,d.native_args[1]
    assert_equal A::EMPTY_INDEX,d.native_args[2]
    assert_equal 1,d.neutral.w
    assert_nil d.viewfile
    assert_empty $bitmaps
    assert_equal [[],{}],d.getEncounterMapAreas
    assert_equal [],d.pbGetEncounterPoints
    d.pbEndScene
    assert d.neutral.disposed?
    assert_equal @index,GameData::TownMap.data
  end
  def test_dex_scope_filters_native_mixed_records_never_changes_catalog
    d=PokemonPokedexInfo_Scene.new
    d.pbStartScene([:PIKACHU],0,51)
    assert_equal 38,d.native_args[-1]
    assert_equal "Graphics/UI/Town Map/Regions/kanto.png",d.viewfile
    assert_equal [340],d.pbGetEncounterPoints
    assert_equal [[340],{Land:[340]}],d.getEncounterMapAreas
    d.switchAreaRegion
    assert_equal 38,d.native_args[-1]
    travel(700,"JOHTO")
    assert_empty d.pbGetEncounterPoints
    d.pbEndScene
    d.pbStartScene([:PIKACHU],0,51)
    assert_equal [700],d.pbGetEncounterPoints
    assert_equal @index,GameData::TownMap.data
  end
end
