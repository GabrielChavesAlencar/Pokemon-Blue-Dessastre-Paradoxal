require_relative "../scripts/regions/GalarRoute1EncounterSource"
require_relative "../scripts/regions/GalarRoute1VisibleBattle"
class FixturePlayer
  def able_pokemon_count; 1; end
end
module EventHandlers
  def self.trigger(event,pokemon)
    raise unless event==:on_wild_species_chosen && $game_temp.encounter_type==:Land
    pokemon[1]+=1
    pokemon[0]=:BLIPBUG if $override_species
  end
end
module WildBattle
  def self.start(mon,can_override:)
    $battles << [mon,can_override,$game_temp.force_single_battle,$game_temp.encounter_type]
    false # A valid battle loss still consumes this contact.
  end
end
def ck(v); raise "native contact fixture failed" unless v; end
$PokemonGlobal=Object.new
$game_map=Struct.new(:map_id).new(7011)
$game_player=Struct.new(:x,:y).new(4,9)
$player=FixturePlayer.new
$game_temp=Struct.new(:in_battle,:battle_rules,:encounter_type,:force_single_battle,:encounter_triggered).new(false,{},nil,false,false)
$PokemonEncounters=Object.new
def $PokemonEncounters.allow_encounter?(mon,repel)
  raise "did not invoke stock scope" unless mon==[:SKWOVET,4] && $game_temp.encounter_type==:Land
  !repel
end
$battles=[]
sprite=Object.new
scope=[Object.new,$game_map,$game_player].freeze
receipt={native_actor:sprite,actor_id:91}.freeze
token={actor:91,at:[4,9].freeze,species: :SKWOVET,level:3,map:$game_map,player:$player}.freeze
row={native:sprite,scope:scope,token:token}.freeze
step={from:[4,8].freeze,to:[4,9].freeze,map:$game_map,actor:$game_player,trainer:$player,meta:$PokemonGlobal,repel:true}.freeze
battle=BlueGalarRoute1VisibleBattle.bind(step_for: ->(r){step if r.equal?(receipt)})
ck(!battle.prepare(receipt,row) && !$game_temp.encounter_type && $battles.empty?)
step=step.merge(repel:false,from:[4,9].freeze).freeze
ck(!battle.prepare(receipt,row))
step=step.merge(from:[4,8].freeze).freeze
$override_species=true
ck(!battle.prepare(receipt,row))
$override_species=false
ck(battle.prepare(receipt,row))
ck(!battle.battle([:SKWOVET,3],scope,receipt.dup) && $battles.empty?)
ck(battle.prepare(receipt,row) && battle.battle([:SKWOVET,3],scope,receipt))
ck($battles==[[[:SKWOVET,4],true,true,:Land]])
ck($game_temp.encounter_triggered && !$game_temp.encounter_type && !$game_temp.force_single_battle)
ck(!battle.battle([:SKWOVET,3],scope,receipt))
puts "MAPID_GALAR_G01B_ROUTE1_VISIBLE_NATIVE_BATTLE_SOURCE_OK native=false installer=false"
