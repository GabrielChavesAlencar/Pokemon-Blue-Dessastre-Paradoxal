# frozen_string_literal: true
require "json"
require "digest"
out, mon, form = ARGV
require File.join(out, "Data/blue-paldea-habitat/Runtime")
Base = File.read(mon, encoding: "UTF-8").scan(/^\[([A-Z_0-9]+)\]/).flatten.map(&:to_sym).freeze
notes = File.read(form, encoding: "UTF-8")
wanted = { GEODUDE_1: ["GEODUDE,1","Alolan"], GRAVELER_1: ["GRAVELER,1","Alolan"],
           DEERLING_2: ["DEERLING,2","Autumn Form"], SAWSBUCK_2: ["SAWSBUCK,2","Autumn Form"] }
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
config=JSON.parse(File.read(File.join(out,"Data/blue-paldea-habitat/Canyon8084.json")))
m=config.fetch("maps").first
edition, period=:scarlet,:morning
get_sha=->(mid) { Digest::SHA256.file(File.join(out,"Data",format("Map%03d.rxdata",mid))).hexdigest }
BluePaldeaHabitat.bind!(config,terrain_number:241,edition:-> { edition },daypart:-> { period },map_digest:get_sha)
$game_map=TestMap.new(8084,*m.fetch("shape"),Safe)
$PokemonGlobal=Global.new(false,false)
checks=0
x=->(result) { raise "Canyon encounter assertion #{checks+1} failed" unless result; checks+=1 }
enc=PokemonEncounters.new
hab=m.fetch("habitats").first
x.call(hab.fetch("cells").length==45 && m.fetch("reserved").length==34)
[:scarlet,:violet].each do |ver|
  edition=ver
  [:morning,:day,:evening,:night].each do |clock|
    period=clock
    hab.fetch("cells").each do |p|
      $game_player=Player.new(*p)
      x.call(enc.encounter_possible_here? && enc.encounter_triggered?(:Land) && !enc.encounter_triggered?(:Land,true))
      x.call(enc.choose_wild_pokemon(:Land)==[:GEODUDE_1,59,70])
      x.call(BluePaldeaHabitat.here.last==[[40,:GEODUDE_1,59,70],[15,:GRAVELER_1,59,70],
                                          [40,:TYROGUE,59,70],[20,:DEERLING_2,59,70],[9,:SAWSBUCK_2,59,70]])
    end
  end
end
m.fetch("reserved").each do |p|
  $game_player=Player.new(*p)
  x.call(!enc.encounter_possible_here? && enc.encounter_type.nil?)
end
[[28,32],[53,20],[23,33],[42,42],[29,0],[0,0]].each do |p|
  $game_player=Player.new(*p)
  x.call(!enc.encounter_possible_here?)
end
$game_player=Player.new(*hab.fetch("cells").first)
$game_map.tag=Water
x.call(!enc.encounter_possible_here?)
$game_map.tag=Safe
$PokemonGlobal.surfing=true
x.call(!enc.encounter_possible_here?)
$PokemonGlobal.surfing=false
$PokemonGlobal[1]=true
x.call(!enc.encounter_possible_here?)
$PokemonGlobal[1]=false
$game_map.map_id=8082
x.call(enc.choose_wild_pokemon(:Land)==[:PIDGEY,5,5])
puts "PALDEA_BB_CANYON_WALK_ENCOUNTERS_RUNTIME_FIXTURE_OK #{checks}"
