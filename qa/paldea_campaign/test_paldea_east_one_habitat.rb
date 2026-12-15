# frozen_string_literal: true
require "digest"
require "json"
dir,common,gen9,forms = ARGV
require File.join(dir,"Data/blue-paldea-habitat/Runtime")
StockSpecies=[common,gen9].flat_map { |path| File.read(path, encoding: "UTF-8").scan(/^\[([A-Z_0-9]+)\]/).flatten }.uniq.map(&:to_sym).freeze
Tag=Struct.new(:id_number,:land_wild_encounters,:shows_grass_rustle,:deep_bush,:can_surf,:ice,:ledge)
Dune=Tag.new(241,true,false,false,false,false,false)
Water=Tag.new(7,false,false,false,true,false,false)
FormDeclaration=File.read(forms, encoding: 'UTF-8')
module GameData
  class Species
    def self.exists?(id); StockSpecies.include?(id) || (id==:DEERLING_1 && FormDeclaration.match?(/^\[DEERLING,1\]\r?\nFormName = Summer Form\r?$/)); end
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
config=JSON.parse(File.read(File.join(dir,"Data/blue-paldea-habitat/BaseThree.json")))
edition,period=:scarlet,:morning
pick=->(mid) { config.fetch("maps").find { |obj| obj.fetch("map_id")==mid } }
m=pick.call(8021)
get_sha=->(mid) { Digest::SHA256.file(File.join(dir,"Data",format("Map%03d.rxdata",mid))).hexdigest }
BluePaldeaHabitat.bind!(config,terrain_number:241,edition:-> { edition },daypart:-> { period },map_digest:get_sha)
$game_map=FixtureMap.new(8021,*m.fetch("shape"),Dune)
$PokemonGlobal=Global.new(false,false)
enc=PokemonEncounters.new
checks=0
ck=->(result) { raise "East One native runtime fixture assertion #{checks+1} failed" unless result; checks+=1 }
core=[[40,:SKIPLOOM,18,23],[2,:DUNSPARCE,17,23],[70,:DEERLING_1,17,23],[60,:LITLEO,18,23],
      [10,:STEENEE,21,23],[30,:ROOKIDEE,17,23],[20,:CORVISQUIRE,18,23],[80,:LECHONK,17,18],
      [10,:PAWMO,18,23],[2,:TOEDSCOOL,18,23]]
ck.call(config.fetch("maps").map { |obj| obj.fetch("map_id") }.sort==[8013,8021,8034])
h=m.fetch("habitats").first
ck.call(h.fetch("cells").length==9)
[:scarlet,:violet].each do |ver|
  edition=ver
  [:morning,:day,:evening,:night].each do |time|
    period=time
    expected=core.dup
    expected << [20,:GULPIN,17,17] if ver==:violet
    expected << [40,:MURKROW,17,23] if [:evening,:night].include?(time)
    h.fetch("cells").each do |p|
      $game_player=Player.new(*p)
      ck.call(BluePaldeaHabitat.here.last==expected)
      ck.call(enc.encounter_type==:Land && enc.encounter_triggered?(:Land) && !enc.encounter_triggered?(:Land,true))
      ck.call(enc.choose_wild_pokemon(:Land)==expected.last[1..])
    end
  end
end
(m.fetch("reserved")+[[92,29],[51,20],[34,26],[17,3]]).each do |p|
  $game_player=Player.new(*p)
  ck.call(!enc.encounter_possible_here? && enc.encounter_type.nil?)
end
$game_player=Player.new(*h.fetch("cells").first)
$game_map.tag=Water
ck.call(!enc.encounter_possible_here?)
$game_map.tag=Dune
$PokemonGlobal.surfing=true
ck.call(!enc.encounter_possible_here?)
$PokemonGlobal.surfing=false
$PokemonGlobal[1]=true
ck.call(!enc.encounter_possible_here?)
$PokemonGlobal[1]=false
[[8013,:STARLY],[8034,:STONJOURNER]].each do |id,mon|
  edition=:scarlet
  period=:day
  other=pick.call(id)
  $game_map=FixtureMap.new(id,*other.fetch("shape"),Dune)
  $game_player=Player.new(*other.fetch("habitats").first.fetch("cells").first)
  ck.call(enc.choose_wild_pokemon(:Land).first==mon)
end
$game_map.map_id=8005
ck.call(enc.choose_wild_pokemon(:Land)==[:PIDGEY,5,5])
puts "PALDEA_EAST_ONE_PRAIRIE_COMPOSE_FIXTURE_OK #{checks}"
