# frozen_string_literal: true
require "json"
require "digest"
run, pbs = ARGV
require File.join(run, "Data/blue-paldea-habitat/Runtime")
Allowed = File.read(pbs, encoding: "UTF-8").scan(/^\[([A-Z_0-9]+)\]/).flatten.map(&:to_sym).freeze
Tag = Struct.new(:id_number,:land_wild_encounters,:shows_grass_rustle,:deep_bush,:can_surf,:ice,:ledge)
FloorTag = Tag.new(241,true,false,false,false,false,false)
WetTag = Tag.new(7,false,false,false,true,false,false)
module GameData
  class Species
    def self.exists?(id); Allowed.include?(id); end
  end
  class TerrainTag
    def self.get(id); id==241 ? FloorTag : nil; end
  end
end
Map = Struct.new(:map_id,:width,:height,:tag) { def terrain_tag(*); tag; end }
Player = Struct.new(:x,:y)
Global = Struct.new(:surfing,:forced_movement?)
class PokemonEncounters
  def initialize
    @encounter_tables={Land:[[1,:PIDGEY,5,5]]}
    @step_chances={Land:99}
  end
  def encounter_possible_here?; true; end
  def encounter_type; :Land; end
  def encounter_triggered?(kind,repel=false,_step=true)
    !repel && @step_chances.fetch(kind)==17
  end
  def choose_wild_pokemon(kind,_rolls=1); @encounter_tables.fetch(kind).last[1..]; end
end
cfg=JSON.parse(File.read(File.join(run,"Data/blue-paldea-habitat/Savanna8082.json")))
map=cfg.fetch("maps").first
edition, period=:scarlet,:morning
digest=->(mid) { Digest::SHA256.file(File.join(run,"Data",format("Map%03d.rxdata",mid))).hexdigest }
BluePaldeaHabitat.bind!(cfg,terrain_number:241,edition:-> { edition },daypart:-> { period },map_digest:digest)
$game_map=Map.new(8082,*map.fetch("shape"),FloorTag)
$PokemonGlobal=Global.new(false,false)
e=PokemonEncounters.new
checks=0
check=->(result) { raise "Savanna source assertion #{checks+1} failed" unless result; checks+=1 }
prairie, plateau = map.fetch("habitats")
check.call([prairie.fetch("cells").length,plateau.fetch("cells").length]==[47,7])
[:scarlet,:violet].each do |ver|
  edition=ver
  [:morning,:day,:evening,:night].each do |p|
    period=p
    [prairie,plateau].each do |hab|
      $game_player=Player.new(*hab.fetch("cells").first)
      before_dark=[:morning,:day].include?(p)
      check.call(e.encounter_possible_here? && e.encounter_triggered?(:Land))
      check.call(!e.encounter_triggered?(:Land,true))
      chosen=e.choose_wild_pokemon(:Land)
      expected=before_dark ? (hab.equal?(prairie) ? :VENONAT : :SAWSBUCK) : :LITLEO
      check.call(chosen==[expected,55,67])
      native_rows=BluePaldeaHabitat.here.last.to_h { |weight,mon,*| [mon,weight] }
      check.call(native_rows[:DODUO]==(before_dark ? 30 : 18)) if hab.equal?(prairie)
      check.call(!native_rows.key?(:DODUO) && native_rows[:DEERLING]==25) if hab.equal?(plateau)
    end
  end
end
map.fetch("reserved").each do |xy|
  $game_player=Player.new(*xy)
  check.call(!e.encounter_possible_here? && e.choose_wild_pokemon(:Land).nil?)
end
$game_player=Player.new(*prairie.fetch("cells").first)
$game_map.tag=WetTag
$PokemonGlobal.surfing=true
check.call(!e.encounter_possible_here?)
$game_map.tag=FloorTag
check.call(!e.encounter_possible_here?)
$PokemonGlobal.surfing=false
$PokemonGlobal[1]=true
check.call(!e.encounter_possible_here?)
$PokemonGlobal[1]=false
$game_map.map_id=8083
check.call(e.choose_wild_pokemon(:Land).first==:PIDGEY)
puts "PALDEA_BB_SAVANNA_WALK_ENCOUNTERS_RUNTIME_FIXTURE_OK #{checks}"
