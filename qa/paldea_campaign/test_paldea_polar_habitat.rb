# frozen_string_literal: true
require "json"
require "digest"
out, mon, form = ARGV
require File.join(out, "Data/blue-paldea-habitat/Runtime")
Base = File.read(mon, encoding: "UTF-8").scan(/^\[([A-Z_0-9]+)\]/).flatten.map(&:to_sym).freeze
notes = File.read(form, encoding: "UTF-8")
wanted = { GEODUDE_1: ["GEODUDE,1","Alolan"], GRAVELER_1: ["GRAVELER,1","Alolan"],
           DEERLING_2: ["DEERLING,2","Autumn Form"], SAWSBUCK_2: ["SAWSBUCK,2","Autumn Form"],
           DEERLING_3: ["DEERLING,3","Winter Form"], SAWSBUCK_3: ["SAWSBUCK,3","Winter Form"],
           VULPIX_1: ["VULPIX,1","Alolan"], SANDSHREW_1: ["SANDSHREW,1","Alolan"] }
Forms = wanted.map do |name,(key,title)|
  header, block = notes.split(/^\[/).map { |s| s.split("]",2) }.find { |k,_| k == key }
  raise "Unexpected form #{name}" unless header && block.lines.any? { |l| l.strip == "FormName = #{title}" }
  name
end.freeze
Tag = Struct.new(:id_number,:land_wild_encounters,:shows_grass_rustle,:deep_bush,:can_surf,:ice,:ledge)
Safe = Tag.new(241,true,false,false,false,false,false)
Water = Tag.new(7,false,false,false,true,false,false)
module GameData
  class Species
    def self.exists?(id); Base.include?(id) || Forms.include?(id); end
  end
  class TerrainTag
    def self.get(id); id == 241 ? Safe : nil; end
  end
end
TestMap = Struct.new(:map_id,:width,:height,:tag) { def terrain_tag(*); tag; end }
Player = Struct.new(:x,:y)
Global = Struct.new(:surfing,:forced_movement?)
class PokemonEncounters
  def initialize
    @encounter_tables={Land:[[1,:PIDGEY,5,5]]}
    @step_chances={Land:99}
  end
  def encounter_possible_here?; true; end
  def encounter_type; :Land; end
  def encounter_triggered?(kind,repel=false,_step=true); !repel && @step_chances.fetch(kind)==17; end
  def choose_wild_pokemon(kind,_rolls=1); @encounter_tables.fetch(kind).first[1..]; end
end

config=JSON.parse(File.read(File.join(out,"Data/blue-paldea-habitat/Terarium3.json")))
map=->(mid) { config.fetch("maps").find { |m| m.fetch("map_id")==mid } }
edition, period=:scarlet,:morning
get_sha=->(mid) { Digest::SHA256.file(File.join(out,"Data",format("Map%03d.rxdata",mid))).hexdigest }
BluePaldeaHabitat.bind!(config,terrain_number:241,edition:-> { edition },daypart:-> { period },map_digest:get_sha)
$PokemonGlobal=Global.new(false,false)
checks=0
assert=->(result) { raise "Polar encounter assertion #{checks+1} failed" unless result; checks+=1 }
enc=PokemonEncounters.new
ice=Tag.new(242,false,false,false,false,true,false)
assert.call(config.fetch("maps").map { |m| m["map_id"] }==[8082,8084,8085])
m=map.call(8085)
$game_map=TestMap.new(8085,*m.fetch("shape"),Safe)
h=m.fetch("habitats").first
assert.call(h.fetch("cells").length==9 && m.fetch("reserved").length==16)
common=%i[PORYGON SNUBBULL GRANBULL SMEARGLE BELDUM METANG SNOVER ABOMASNOW MINCCINO CINCCINO DEERLING_3 SAWSBUCK_3 CUBCHOO BEARTIC]
weight=[7,25,6,3,4,1,30,12,30,3,25,9,30,12]
by_edition={scarlet: :VULPIX_1, violet: :SANDSHREW_1}
by_edition.each do |ver,exclusive|
  edition=ver
  [:morning,:day,:evening,:night].each do |clock|
    period=clock
    h.fetch("cells").each do |p|
      $game_player=Player.new(*p)
      available=BluePaldeaHabitat.here
      rows=available.last
      assert.call(rows.map { |row| row[1] }==[exclusive,*common])
      assert.call(rows.map(&:first)==[50,*weight] && rows.all? { |row| row[2..]==[62,71] })
      assert.call(enc.encounter_possible_here? && enc.encounter_type==:Land)
      assert.call(enc.encounter_triggered?(:Land) && !enc.encounter_triggered?(:Land,true))
      assert.call(enc.choose_wild_pokemon(:Land)==[exclusive,62,71])
    end
  end
end
m.fetch("reserved").each do |p|
  $game_player=Player.new(*p)
  assert.call(!enc.encounter_possible_here? && !enc.encounter_type)
end
# Coordinates on the icy lake, court steps, cave passage, and two canvas seams.
[[44,21],[22,33],[45,47],[29,62],[62,50],[0,0]].each do |p|
  $game_player=Player.new(*p)
  assert.call(!enc.encounter_possible_here?)
end
$game_player=Player.new(*h.fetch("cells").first)
$game_map.tag=ice
assert.call(!enc.encounter_possible_here?)
$game_map.tag=Water
assert.call(!enc.encounter_possible_here?)
$game_map.tag=Safe
$PokemonGlobal.surfing=true
assert.call(!enc.encounter_possible_here?)
$PokemonGlobal.surfing=false
$PokemonGlobal[1]=true
assert.call(!enc.encounter_possible_here?)
$PokemonGlobal[1]=false
[8082,8084].each do |id|
  m=map.call(id)
  $game_map=TestMap.new(id,*m.fetch("shape"),Safe)
  $game_player=Player.new(*m.fetch("habitats").first.fetch("cells").first)
  assert.call(enc.choose_wild_pokemon(:Land)==(id==8082 ? [:DODUO,55,67] : [:GEODUDE_1,59,70]))
end
$game_map.map_id=8083
assert.call(enc.choose_wild_pokemon(:Land)==[:PIDGEY,5,5])
puts "PALDEA_BB_POLAR_SNOWFIELD_COMPOSE_FIXTURE_OK #{checks}"
