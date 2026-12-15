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
  def encounter_triggered?(kind,repel=false,_step=true); !repel && @step_chances.fetch(kind)==17; end
  def choose_wild_pokemon(kind,_rolls=1); @encounter_tables.fetch(kind).last[1..]; end
end
config=JSON.parse(File.read(File.join(dir,"Data/blue-paldea-habitat/Asado8034.json")))
m=config.fetch("maps").first
edition,period=:scarlet,:morning
digest=->(mid) { Digest::SHA256.file(File.join(dir,"Data",format("Map%03d.rxdata",mid))).hexdigest }
BluePaldeaHabitat.bind!(config,terrain_number:241,edition:-> { edition },daypart:-> { period },map_digest:digest)
$game_map=FixtureMap.new(8034,*m.fetch("shape"),Dune)
$PokemonGlobal=Global.new(false,false)
enc=PokemonEncounters.new
checks=0
x=->(trueish) { raise "Asado assertion #{checks+1} failed" unless trueish; checks+=1 }
common_ids=%i[PHANPY DONPHAN CACNEA RUFFLET LARVESTA SILICOBRA BRAMBLIN CAPSAKID RELLOR]
hab=m.fetch("habitats").first
[:scarlet,:violet].each do |ver|
  edition=ver
  [:morning,:day,:evening,:night].each do |time|
    period=time
    hab.fetch("cells").each do |p|
      $game_player=Player.new(*p)
      rows=BluePaldeaHabitat.here.last
      expected=ver==:scarlet ? common_ids+[:STONJOURNER] : common_ids
      x.call(rows.map { |row| row[1] }==expected)
      x.call(rows.first==[20,:PHANPY,19,22] && rows[2]==[90,:CACNEA,20,24])
      x.call(enc.choose_wild_pokemon(:Land)==(ver==:scarlet ? [:STONJOURNER,20,26] : [:RELLOR,26,26]))
      x.call(enc.encounter_type==:Land && enc.encounter_triggered?(:Land) && !enc.encounter_triggered?(:Land,true))
    end
  end
end
m.fetch("reserved").each do |p|
  $game_player=Player.new(*p)
  x.call(!enc.encounter_possible_here? && enc.encounter_type.nil?)
end
$game_player=Player.new(*hab.fetch("cells").first)
$game_map.tag=Water
x.call(!enc.encounter_possible_here?)
$game_map.tag=Dune
$PokemonGlobal.surfing=true
x.call(!enc.encounter_possible_here?)
$PokemonGlobal.surfing=false
$PokemonGlobal[1]=true
x.call(!enc.encounter_possible_here?)
$PokemonGlobal[1]=false
$game_map.map_id=8012
x.call(enc.choose_wild_pokemon(:Land)==[:PIDGEY,5,5])
puts "PALDEA_ASADO_EAST_DUNE_WALK_FIXTURE_OK #{checks}"
