# frozen_string_literal: true
require "digest"
require "json"
dir,common,gen9 = ARGV
require File.join(dir,"Data/blue-paldea-habitat/Runtime")
StockSpecies=[common,gen9].flat_map { |path| File.read(path, encoding: "UTF-8").scan(/^\[([A-Z_0-9]+)\]/).flatten }.uniq.map(&:to_sym).freeze
Tag=Struct.new(:id_number,:land_wild_encounters,:shows_grass_rustle,:deep_bush,:can_surf,:ice,:ledge)
Dune=Tag.new(241,true,false,false,false,false,false)
Water=Tag.new(7,false,false,false,true,false,false)
module GameData
  class Species
    def self.exists?(id); StockSpecies.include?(id); end
  end
  class TerrainTag
    def self.get(id); id==241 ? Dune : nil; end
  end
end
FixtureMap=Struct.new(:map_id,:width,:height,:tag) { def terrain_tag(*); tag; end }
Player=Struct.new(:x,:y)
Global=Struct.new(:surfing,:forced_movement?)
class PokemonEncounters
  def initialize
    @encounter_tables={Land:[[1,:PIDGEY,5,5]]}
    @step_chances={Land:99}
  end
  def encounter_possible_here?; true; end
  def encounter_type; :Land; end
  def encounter_triggered?(kind,repel=false,_step=true); !repel && @step_chances.fetch(kind)==15; end
  def choose_wild_pokemon(kind,_rolls=1); @encounter_tables.fetch(kind).last[1..]; end
end
config=JSON.parse(File.read(File.join(dir,"Data/blue-paldea-habitat/SouthTwo8013.json")))
m=config.fetch("maps").first
edition,period=:scarlet,:morning
digest=->(mid) { Digest::SHA256.file(File.join(dir,"Data",format("Map%03d.rxdata",mid))).hexdigest }
BluePaldeaHabitat.bind!(config,terrain_number:241,edition:-> { edition },daypart:-> { period },map_digest:digest)
$game_map=FixtureMap.new(8013,*m.fetch("shape"),Dune)
$PokemonGlobal=Global.new(false,false)
enc=PokemonEncounters.new
checks=0
x=->(trueish) { raise "Area Two assertion #{checks+1} failed" unless trueish; checks+=1 }
h=m.fetch("habitats").first
first_five=[[60,:MAREEP,9,14],[60,:HOPPIP,7,8],[1,:HAPPINY,7,14],[60,:FLETCHLING,7,14],[30,:MASCHIFF,10,14]]
[:scarlet,:violet].each do |ver|
  edition=ver
  [:morning,:day,:evening,:night].each do |time|
    period=time
    h.fetch("cells").each do |p|
      $game_player=Player.new(*p)
      selected=BluePaldeaHabitat.here.last
      x.call(selected==(time==:night ? first_five : first_five+[[20,:STARLY,7,14]]))
      x.call(enc.encounter_type==:Land && enc.encounter_triggered?(:Land) && !enc.encounter_triggered?(:Land,true))
      x.call(enc.choose_wild_pokemon(:Land)==(time==:night ? [:MASCHIFF,10,14] : [:STARLY,7,14]))
    end
  end
end
m.fetch("reserved").each do |p|
  $game_player=Player.new(*p)
  x.call(!enc.encounter_possible_here? && !enc.encounter_type)
end
$game_player=Player.new(*h.fetch("cells").first)
$game_map.tag=Water
x.call(!enc.encounter_possible_here?)
$game_map.tag=Dune
$PokemonGlobal.surfing=true
x.call(!enc.encounter_possible_here?)
$PokemonGlobal.surfing=false
$PokemonGlobal[1]=true
x.call(!enc.encounter_possible_here?)
$PokemonGlobal[1]=false
[8003,8012,8034].each do |mid|
  $game_map.map_id=mid
  x.call(enc.choose_wild_pokemon(:Land)==[:PIDGEY,5,5])
end
puts "PALDEA_SOUTH_TWO_PRAIRIE_RUNTIME_FIXTURE_OK #{checks}"
