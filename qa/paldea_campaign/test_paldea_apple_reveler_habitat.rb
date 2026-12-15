# frozen_string_literal: true
require "json"
require "digest"
out, mon = ARGV
require File.join(out, "Data/blue-paldea-habitat/Runtime")
require File.join(out, "Data/blue-paldea-habitat/KitakamiWayHome")
Base = File.read(mon, encoding: "UTF-8").scan(/^\[([A-Z_0-9]+)\]/).flatten.map(&:to_sym).freeze
Tag = Struct.new(:id_number,:land_wild_encounters,:shows_grass_rustle,:deep_bush,:can_surf,:ice,:ledge)
Safe = Tag.new(241,true,false,false,false,false,false)
Water = Tag.new(7,false,false,false,true,false,false)
module GameData
  class Species
    def self.exists?(id); Base.include?(id); end
  end
  class TerrainTag
    def self.get(id); id == 241 ? Safe : nil; end
  end
end
TestMap = Struct.new(:map_id,:width,:height,:tag) { def terrain_tag(*); tag; end }
Player = Struct.new(:x,:y)
Global = Struct.new(:surfing,:forced_movement?,:owned_receipt)
module PaldeaKitakamiSigns
  module G
    def self.base_ending?(g); g.owned_receipt; end
  end
end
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

plan=JSON.parse(File.read(File.join(out,"Data/blue-paldea-habitat/KitakamiPrairie8065_8074.json")))
receipt=JSON.parse(File.read(File.join(out,"kitakami-apple-reveler-habitat-source.json")))
edition,period,post=:scarlet,:morning,false
digest=->(mid) { Digest::SHA256.file(File.join(out,"Data",format("Map%03d.rxdata",mid))).hexdigest }
BluePaldeaHabitat.bind!(plan,terrain_number:241,edition:-> { edition },daypart:-> { period },
                       map_digest:digest,postgame:PaldeaKitakamiPrairieContract.provider)
$PokemonGlobal=Global.new(false,false)
checks=0
assert=->(v) { raise "Kitakami prairie assertion #{checks+1} failed" unless v; checks+=1 }
assert.call((plan["maps"].map { |m| m["map_id"] }-[8065,8074]).empty?)
assert.call(receipt.fetch("new_passable_cells")==0 && receipt.fetch("engine_tested")==false)
enc=PokemonEncounters.new
plan.fetch("maps").each do |m|
  mid=m.fetch("map_id")
  $game_map=TestMap.new(mid,*m.fetch("shape"),Safe)
  habitat=m.fetch("habitats").first
  assert.call(habitat.fetch("cells").length>0 && habitat.fetch("step_chance")==17)
  [:scarlet,:violet].each do |ed|
    edition=ed
    [:morning,:day,:evening,:night].each do |clock|
      period=clock
      [false,true].each do |flag|
        post=flag
        $PokemonGlobal.owned_receipt=post
        habitat.fetch("cells").each do |p|
          $game_player=Player.new(*p)
          current=BluePaldeaHabitat.here
          assert.call(enc.encounter_possible_here? && current.first==:Land && !enc.encounter_triggered?(:Land,true))
          assert.call(enc.encounter_triggered?(:Land) && enc.choose_wild_pokemon(:Land)==current.last.first[1..])
          rows=current.last.to_h { |w,s,l,h| [s,[w,l,h]] }
          assert.call(rows.values.all? { |_,l,h| flag ? (55..61).cover?(l) && h<=61 : (11..17).cover?(l) && h<=17 })
          sun=[:morning,:day].include?(clock)
          assert.call(rows.key?(:STARLY)==sun && !rows.key?(:APPLIN) && !rows.key?(:POLIWAG))
          if mid==8065
            assert.call(rows.fetch(:SENTRET).first==(sun ? 45 : 10) && !rows.key?(:AIPOM))
            assert.call(sun ? !rows.key?(:VOLBEAT) : rows.fetch(:VOLBEAT).first==(ed==:scarlet ? 5 : 30))
            assert.call(sun ? !rows.key?(:ILLUMISE) : rows.fetch(:ILLUMISE).first==(ed==:scarlet ? 30 : 5))
          else
            assert.call(rows.key?(:AIPOM)==(ed==:violet) && !rows.key?(:VOLBEAT))
            assert.call(rows.fetch(:SWINUB).first==(sun ? 10 : 40))
          end
        end
      end
    end
  end
  [*m.fetch("reserved"),*receipt.fetch("maps").fetch(mid.to_s).values_at("actors","stances").flatten(1)].uniq.each do |p|
    $game_player=Player.new(*p)
    assert.call(!enc.encounter_possible_here? && !enc.encounter_triggered?(:Land) && !enc.choose_wild_pokemon(:Land))
  end
  $game_player=Player.new(*habitat.fetch("cells").first)
  $PokemonGlobal.surfing=true
  assert.call(!enc.encounter_possible_here?)
  $PokemonGlobal.surfing=false
  $PokemonGlobal[1]=true
  assert.call(!enc.encounter_possible_here?)
  $PokemonGlobal[1]=false
  $game_map.tag=Water
  assert.call(!enc.encounter_possible_here?)
  $game_map.tag=Safe
  $PokemonGlobal.owned_receipt=:bogus_truthy
  assert.call(BluePaldeaHabitat.here.last.all? { |_,_,lo,_| lo<=17 })
end
[8063,8066,8069,8073,8075,8083].each do |mid|
  $game_map.map_id=mid
  assert.call(!BluePaldeaHabitat.managed? && enc.choose_wild_pokemon(:Land)==[:PIDGEY,5,5])
end
puts "PALDEA_KITAKAMI_DRY_PRAIRIE_NATIVE_API_FIXTURE_OK #{checks}"
