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
  def encounter_triggered?(kind,repel=false,_step=true); !repel && [15,16,17].include?(@step_chances.fetch(kind)); end
  def choose_wild_pokemon(kind,_rolls=1); @encounter_tables.fetch(kind).last[1..]; end
end

o=JSON.parse(File.read(File.join(dir,"Data/blue-paldea-habitat/RunPool.json")))
mid=o.fetch("map_id")
picked=o.fetch("rows").map { |weight,species,lo,hi| [weight,species.to_sym,lo,hi] }
config=JSON.parse(File.read(File.join(dir,"Data/blue-paldea-habitat/BaseFour.json")))
edition,period=:scarlet,:morning
map=->(id) { config.fetch("maps").find { |x| x.fetch("map_id")==id } }
digest=->(id) { Digest::SHA256.file(File.join(dir,"Data",format("Map%03d.rxdata",id))).hexdigest }
BluePaldeaHabitat.bind!(config,terrain_number:241,edition:-> { edition },daypart:-> { period },map_digest:digest)
ctx=map.call(mid)
$game_map=FixtureMap.new(mid,*ctx.fetch("shape"),Dune)
$PokemonGlobal=Global.new(false,false)
enc=PokemonEncounters.new
n=0
ck=->(answer) { raise "Mountain runtime assertion #{n+1} failed" unless answer; n+=1 }
ck.call(config.fetch("maps").map { |r| r.fetch("map_id") }.sort==[8013,8021,8034,mid].sort)
local=ctx.fetch("habitats").first
[:scarlet,:violet].each do |ver|
  edition=ver
  [:morning,:day,:evening,:night].each do |time|
    period=time
    local.fetch("cells").each do |xy|
      $game_player=Player.new(*xy)
      ck.call(BluePaldeaHabitat.here.last==picked)
      ck.call(enc.encounter_possible_here? && enc.encounter_triggered?(:Land) && !enc.encounter_triggered?(:Land,true))
      ck.call(enc.choose_wild_pokemon(:Land)==picked.last[1..])
    end
  end
end
ctx.fetch("reserved").each do |xy|
  $game_player=Player.new(*xy)
  ck.call(!enc.encounter_possible_here? && enc.encounter_type.nil?)
end
$game_player=Player.new(*local.fetch("cells").first)
$game_map.tag=Water
ck.call(!enc.encounter_possible_here?)
$game_map.tag=Dune
$PokemonGlobal.surfing=true
ck.call(!enc.encounter_possible_here?)
$PokemonGlobal.surfing=false
$PokemonGlobal[1]=true
ck.call(!enc.encounter_possible_here?)
$PokemonGlobal[1]=false
edition,period=:scarlet,:day
[[8013,:STARLY],[8021,:TOEDSCOOL],[8034,:STONJOURNER]].each do |other,last|
  m=map.call(other)
  $game_map=FixtureMap.new(other,*m.fetch("shape"),Dune)
  $game_player=Player.new(*m.fetch("habitats").first.fetch("cells").first)
  ck.call(enc.choose_wild_pokemon(:Land).first==last)
end
$game_map.map_id=8004
ck.call(enc.choose_wild_pokemon(:Land)==[:PIDGEY,5,5])
puts "PALDEA_MOUNTAIN_HABITAT_RUNTIME_COMPOSE_FIXTURE_OK #{mid} #{n}"
