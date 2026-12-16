# Rules test against the staged data and extracted Ruby sources. No Game.exe or personal save.
def verify(label, pass)
  raise label unless pass
  puts "OK #{label}"
end
def load_data(path); Marshal.load(File.binread(path)); end
module RPG
  class MapInfo; attr_reader :name,:parent_id; end
  class Tileset; attr_reader :tileset_name; end
  class Map; attr_reader :tileset_id,:events,:width,:height; end
  class Event
    attr_reader :x,:y,:name
    class Page; class Graphic; end; class Condition; end; end
  end
  class EventCommand; end
  class MoveRoute; end
  class MoveCommand; end
  class AudioFile
    attr_reader :name
    def initialize(name,*);@name=name;end
  end
end
class Table; def self._load(s);s;end;end
class Color < Table; end
class Tone < Table; end
module Settings
  BAG_MAX_PER_SLOT = 999
  BAG_MAX_POCKET_SIZE = [-1]*9
  BAG_POCKET_AUTO_SORT = [false]*9
  def self.bag_pocket_names; ["base"]*8+["Z"];end
  def self.get_zcrystal_pocket;9;end
end
module GameData
  module Read
    def get(id);self::DATA.fetch(id);end
    def try_get(id);self::DATA[id];end
    def exists?(id);self::DATA.key?(id);end
  end
  class MapMetadata
    extend Read
    def has_flag?(*);false;end
    attr_reader :town_map_position
    def self.register(**args);DATA[args[:id]]=new;end
  end
  class TownMap;extend Read; attr_reader :point,:real_name;end
  class Encounter;attr_reader :map,:version,:types;def self.each_of_version(version,&block);DATA.each_value(&block);end;end
  class Item
    extend Read
    attr_reader :id,:move,:pocket,:consumable,:flags
    def is_key_item?;flags.include?("KeyItem");end
    def is_HM?;@field_use==4;end
    def is_machine?;[3,4,5].include?(@field_use);end
    def self.register(**args)
      obj=new
      args.each{|k,v|obj.instance_variable_set("@#{k}",v)}
      DATA[args[:id]]=obj
    end
  end
  class Species
    extend Read
    attr_reader :species,:form
    def has_skill?(*);false;end
  end
  module Move;def self.try_get(id);id;end;end
  class TerrainTag
    DATA={}
    attr_reader :id_number,:land_wild_encounters
    def self.register(**opts)
      t=new
      opts.each{|k,v|t.instance_variable_set("@#{k}",v)}
      DATA[opts[:id_number]]=t
    end
    def self.get(number);DATA[number];end
    def shows_grass_rustle;false;end
    alias deep_bush shows_grass_rustle
    alias can_surf deep_bush
    alias ice deep_bush
    alias ledge deep_bush
  end
  MapMetadata::DATA=load_data("Data/map_metadata.dat")
  TownMap::DATA=load_data("Data/town_map.dat")
  Item::DATA=load_data("Data/items.dat")
  Species::DATA=load_data("Data/species.dat")
  Encounter::DATA=load_data("Data/encounters.dat")
end
class Pokemon;def compatible_with_move?(*);false;end;end
module Game; def self.start_new;:fresh;end;end
class PokemonBag_Scene; end
class PokemonRegionMap_Scene; end
class PokemonPokedexInfo_Scene; end
class PokemonEncounters; end
class Scene_Map; def transfer_player;true;end;end
module PaldeaOpeningStarter;end
module PaldeaProvincialTravel;end
def pbRgssExists?(path);File.file?(path);end
load File.join(ENV.fetch("MAPID_TEST_SOURCES"),"WorldGuard.rb")
module BlueRegionalPolicy
  def self.state;{"current"=>"KANTO"};end
  def self.field_result(*);:native;end
end
module BlueRegions
  def self.field_access(*);$prereq;end
  def self.snapshot;{"current"=>"DECADES","travel_history"=>($journeys || [])};end
end
module HiddenMoveHandlers;def self.triggerUseMove(*);false;end;end
module BlueKantoTitle;def self.command_order(*);[0,1,:blue_test_kanto,:blue_test_sinnoh,2];end;end
module BlueMusic
  def self.entry(*);nil;end
  def self.valid_track?(name); File.file?("Audio/BGM/"+name);end
end
source = File.binread("Data/blue-mapid-hoenn-physical-provider.rb")
digest = source[/module BlueMapIDHoennReleaseDigests\b.*?^end\r?$/m]
raise "Digest provider missing" unless digest
TOPLEVEL_BINDING.eval(digest)
module PBDayNight
  def self.isMorning?(*);false;end
  def self.isEvening?(*);false;end
  def self.isNight?(*);$night;end
end
def pbGetTimeNow;Time.now;end
load File.join(ENV.fetch("MAPID_TEST_SOURCES"), "PokemonBag.rb")
load File.join(ENV.fetch("MAPID_TEST_SOURCES"), "BluePocoKantoFlashPort.rb")
module PaldeaTreasureHunt
  module A
    STORE=:@blue_paldea_sv_opening_v1
    def self.current_state(g);g.instance_variable_get(STORE)||{};end
  end
  module F
    def self.owner?(map,event,id,label);map.events[id].equal?(event) && event.name==label;end
  end
  def self.announced?(g);$announced;end
  def self.briefed?(g);$announced;end
end
load "Data/MapIDWorld.rb"
verify("early mount",BlueMapIDRegionalPrologue.exact_world?(load_data("Data/MapInfos.rxdata")))
load "Data/MapIDRegional.rb"
verify("world",BlueMapIDRegionalPrologue.exact_world?(load_data("Data/MapInfos.rxdata")))
verify("missing map",!BlueMapIDRegionalPrologue.exact_world?(MapIDRegional.maps.reject { |k,_| k==8064 }))
verify("duplicate region",!BlueMapIDRegionalPrologue.exact_world?(MapIDRegional.maps.merge(8999=>MapIDRegional.maps[8064])))
$game_system=Struct.new(:playing_bgm) { def bgm_stop;self.playing_bgm=nil;end }.new("Galar")
verify("new game music",Game.start_new==:fresh && !$game_system.playing_bgm)
verify("title",BlueKantoTitle.command_order([],true)==[0,1,2])
verify("pocket",Settings.bag_pocket_names[9]=="TMs/HMs" && Settings.get_zcrystal_pocket==9)
$bag=PokemonBag.new
old=Array.new(10){[]}
old[8]=[[:BICYCLE,1],[:BLUE_KANTO_HM_FLASH,1]]
old[9]=[[:HM01,1],[:TM01,1],[:UNKNOWN_LEGACY,2]]
$bag.instance_variable_set(:@pockets,old)
$bag=Marshal.load(Marshal.dump($bag))
verify("old saves", $bag.has?(:BLUE_KANTO_HM_FLASH) && $bag.pockets[10].size==3 &&
       $bag.pockets[8]==[[:BICYCLE,1]] && $bag.pockets[9]==[[:UNKNOWN_LEGACY,2]])
verify("repeat load",Marshal.load(Marshal.dump($bag)).pockets==$bag.pockets)
class Member < Pokemon
  attr_accessor :species_data
  def egg?;false;end
  def fainted?;false;end
end
$game_map=Struct.new(:map_id).new(352)
mon=Member.new
$player=Struct.new(:party).new([mon])
[:VOLTORB,:CLEFAIRY].each do |id|
  mon.species_data=GameData::Species.get(id)
  $prereq=:badge
  verify("badge #{id}",BlueRegionalPolicy.field_result(:FLASH,mon)==:badge)
  $prereq=:tool
  verify("field #{id}",BlueRegionalPolicy.field_result(:FLASH,mon)==:allowed)
end
$bag.remove(:BLUE_KANTO_HM_FLASH)
verify("missing HM",BlueRegionalPolicy.field_result(:FLASH,mon)==:hm)
MapStub=Struct.new(:map_id,:width,:height,:events) do
  def terrain_tag(x,y);GameData::TerrainTag.get(241);end
end
$game_map=MapStub.new(655,20,15,load_data("Data/Map655.rxdata").events)
$game_player=Struct.new(:x,:y).new(4,3)
progress={}
event=$game_map.events.fetch(1)
claim=-> {BlueKantoRoute16Fly.receive(map:$game_map,event:event,player:$game_player,
 expected:[655,1,"Kanto: Route 16 Fly gift [QA]",[4,2],[4,3]],progress:progress,bag:$bag,item_db:GameData::Item)}
verify("single gift",claim.call==:received && claim.call==:already_received && $bag.quantity(:HM02)==1)
GlobalStub=Struct.new(:visitedMaps,:surfing,:encounter_version)
$PokemonGlobal=GlobalStub.new({},false,0)
$game_temp=Struct.new(:fly_destination,:player_new_map_id,:player_new_x,:player_new_y,:player_transferring).new
$game_map.map_id=381
verify("Erika",pbGetTrainerBattleBGMFromType(:BLUE_KANTO_LEADER_ERIKA).name.include?("1-27."))
$game_map.map_id=4002
verify("regional audio",!MapIDRegional.erika?(:BLUE_KANTO_LEADER_ERIKA))
dest=GameData::TownMap.get(0).point.map{|p|p[4,3]}.find{|row|row[0] && MapIDRegional.position(row[0])}
$PokemonGlobal.visitedMaps[dest.first]=true
$game_temp.fly_destination=dest
verify("cross region",!pbFlyToNewLocation && !$game_temp.fly_destination)
$game_map.map_id=dest[0]
$PokemonGlobal.visitedMaps.clear
verify("unvisited",!MapIDRegional.allowed?(dest))
$PokemonGlobal.visitedMaps[dest[0]]=true
verify("invalid coordinate",!MapIDRegional.allowed?([dest.first,9999,9999]))
valid=GameData::TownMap.get(0).point.filter_map do |p|
 next unless p[4]
 $PokemonGlobal.visitedMaps[p[4]]=true
 p[4,3] if MapIDRegional.allowed?(p[4,3])
end
verify("local registered destination",!valid.empty?)
verify("forged flight",!MapIDRegional.selected?(valid.first))
point = valid.first.dup
verify("actual choice",MapIDRegional.select_flight(point) && MapIDRegional.selected?(point))
point[2]+=1
verify("changed queue",!MapIDRegional.selected?(point))
$journeys = [["DECADES","KANTO"]]
verify("changed history",!MapIDRegional.selected?(valid.first))
MapIDRegional.select_flight(valid.first)
Game.start_new
verify("fresh session",!MapIDRegional.selected?(valid.first))
Thread.current[:mapid_flight]=[MapIDRegional.context,valid.first]
$game_temp.player_new_map_id=381
verify("stale transfer",catch(:mapid_cancel_flight){Scene_Map.new.transfer_player}==false)
Thread.current[:mapid_flight]=nil
$game_map=MapStub.new(8013,69,52,{})
$game_player.x=35
$game_player.y=37
verify("no edition",!BluePaldeaHabitat.here)
%w[scarlet violet].each do |ed|
 $PokemonGlobal.instance_variable_set(:@blue_paldea_sv_opening_v1,{"poco_rescue_version"=>ed})
 [true,false].each do |night|
   $night=night
   rows=BluePaldeaHabitat.here[2]
   verify("prairie #{ed} night=#{night}",rows.any?{|r|r[1]==:STARLY}==!night &&
     MapIDRegional.habitats(:STARLY).empty? == night)
 end
end
$PokemonGlobal.surfing=true
verify("water separation",!BluePaldeaHabitat.here)
if BluePaldeaHabitat.dex_maps.include?(8014)
  $PokemonGlobal.surfing=false
  $game_map=MapStub.new(8014,*MAPID_HABITATS["maps"].find{|m|m["map_id"]==8014}["shape"],{})
  $game_player.x,$game_player.y=29,16
  verify("rocky habitat",BluePaldeaHabitat.here[2].any?{|r|r[1]==:NACLI} &&
    MapIDRegional.habitats(:NACLI).include?(MapIDRegional.maps[8014].name.delete_suffix(" [QA]")))
  $game_player.x,$game_player.y=2,25
  verify("protected entrance",!BluePaldeaHabitat.here)
end
$PokemonGlobal.surfing=false
$game_map=MapStub.new(8013,69,52,{})
verify("reserved",MAPID_HABITATS["maps"][0]["reserved"].all?{|x,y|$game_player.x=x;$game_player.y=y;!BluePaldeaHabitat.here})
# Run the mounted Kitakami events with controlled dialog/battle outcomes.
def fixture(mid,id,x,y)
  map=load_data("Data/Map#{mid}.rxdata")
  {map:MapStub.new(mid,map.width,map.height,map.events),event:map.events.fetch(id),
    id:id,player:Struct.new(:x,:y).new(x,y),global:$PokemonGlobal}
end
school=fixture(8031,14,18,13)
road=fixture(8064,1,27,59)
yes=->(*){true}
no=->(*){false}
visit=PaldeaKitakamiVisit
study=PaldeaMossuiStudy
$announced=false
verify("pre-hunt",visit.step(:invitation,**school,present:yes)==:locked)
$announced=true
verify("decline",visit.step(:invitation,**school,present:no)==:postponed && !visit.phase($PokemonGlobal))
verify("accept",visit.step(:invitation,**school,present:yes)==:recorded)
verify("Briar",visit.step(:briefing,**road,present:yes)==:recorded)
verify("Mossui road",visit.road?(:to_town,**fixture(8064,2,41,21)) && visit.road?(:to_road,**fixture(8063,1,1,30)))
verify("no early return",!study.confirm_transfer(:home,**road,bag:$bag,choose:yes,still_here:yes))
carmine=fixture(8063,2,15,16)
fight=PaldeaMossuiOpening
verify("incomplete fight",fight.challenge(**carmine,battle:->(*){0})==:not_completed)
copy=Marshal.load(Marshal.dump($PokemonGlobal))
verify("loss no prize",fight.challenge(**carmine.merge(global:copy),battle:->(*){2})==[:lost,0])
verify("Carmine",fight.challenge(**carmine,battle:->(*){1}).last>0)
verify("no second prize",fight.challenge(**carmine,battle:->(*){1})==:already_done)
desk=fixture(8063,4,44,10)
desk[:character]=desk.delete(:player)
def $player.heal_party;true;end
progress=-> {study.progress(**desk,healer:$player,bag:$bag,present:yes,still_here:yes,item_available:study.method(:register_item))}
verify("study",3.times.map{progress.call}==[:checked_in,:rested,:briefed])
progress.call
verify("Roto-Stick", $bag.quantity(study::ITEM)==1)
if defined?(PaldeaKitakamiSigns)
  eval(File.read(File.join(ENV.fetch("MAPID_TEST_SOURCES"),"dlc_continuation_test.rb")),binding)
end
verify("return",study.confirm_transfer(:home,**road,bag:$bag,choose:yes,still_here:yes))
$PokemonGlobal=Marshal.load(Marshal.dump($PokemonGlobal))
verify("revisit after reload",study.confirm_transfer(:road,**school.merge(global:$PokemonGlobal),bag:$bag,choose:yes,still_here:yes))
verify("Blueberry blocked",!PaldeaExpansionGate.blueberry_story?($PokemonGlobal))

if defined?(PaldeaArtazonBrassius)
  eval(File.read(File.join(ENV.fetch("MAPID_TEST_SOURCES"),"artazon_test.rb")),binding)
end
if defined?(MapIDPaldeaMusic)
  verify("Paldea tracks",MapIDPaldeaMusic::MEDIA.size==15)
  prior=RPG::AudioFile.new("Foreign")
  $game_map.map_id=8013
  verify("SV wild",MapIDPaldeaMusic.choose(:wild,prior).name=="Blue_Paldea_SV_021.ogg")
  verify("SV trainer",MapIDPaldeaMusic.choose(:trainer,prior).name=="Blue_Paldea_SV_039.ogg")
  verify("SV silence",MapIDPaldeaMusic.choose(:trainer,RPG::AudioFile.new("")).name.empty?)
  [372,4000,8063].each do |id|
    $game_map.map_id=id
    verify("Outside SV opening #{id}",MapIDPaldeaMusic.choose(:trainer,prior).equal?(prior))
  end
end
