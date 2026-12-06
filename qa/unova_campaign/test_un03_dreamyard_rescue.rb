require "json"
require "ostruct"
class PokemonGlobalMetadata; end
module BlueRegionData
  REGISTRY=JSON.parse(File.read("site/public/data/regions.json"))
end
module GameData
  module TrainerType
    def self.exists?(key)
      $types.include?(key)
    end
  end
end
require_relative "../../scripts/battle_polish/Regions"
require_relative "un03_kanto_fennel_cut"
require_relative "un03_kanto_dreamyard_cut_event"
require_relative "un03_fennel_followup"
require_relative "un03_dreamyard_rescue"
def check(ok,message)
  raise message unless ok
end
flow=BlueUnovaDreamyardRescue
$types=flow::PARTIES.map { |row| row[2] }
$decisions=[]
$outcomes=[2,1,2,1]
flow.define_singleton_method(:battle) do |species,moves,type|
  $decisions<<[species,moves,type]
  $outcomes.shift
end
$PokemonGlobal=PokemonGlobalMetadata.new
state=BlueRegions.new_state("UNOVA")
$PokemonGlobal.blue_regions=state
$player=OpenStruct.new(able_pokemon_count:1)
$game_map=OpenStruct.new(map_id:4018)
$game_player=OpenStruct.new(x:26,y:12,direction:6)
check(BlueRegions.award(state,"UNOVA","TRIO"),"failed to set scratch badge")
marks=[BlueUnovaFennelCut::LOCAL_EVENT]
state["field_events"]["UNOVA"]=marks.dup
check(!flow.play && $decisions.empty?,"battle before Cut")
marks<<BlueUnovaDreamyardCut::CUT
state["field_events"]["UNOVA"]=marks.dup
$game_player.x=25
check(!flow.play && $decisions.empty?,"battle away from Munna")
$game_player.x=26
$types=[]
check(!flow.play && $decisions.empty?,"unregistered actor battle allowed")
$types=flow::PARTIES.map { |row| row[2] }
check(!flow.play && state["field_events"]["UNOVA"]==marks,"loss advanced first fight")
check(flow.play && state["field_events"]["UNOVA"]==marks+[flow::PARTIES[0][3]],"first win incorrectly latched")
state=Marshal.load(Marshal.dump(state))
$PokemonGlobal.blue_regions=state
check(!flow.play && state["field_events"]["UNOVA"]==marks+[flow::PARTIES[0][3]],"loss advanced second fight")
check(flow.play && !flow.play &&
      state["field_events"]["UNOVA"]==marks+flow::PARTIES.map { |e| e[3] }+[flow::FINISH],
      "rescue not persistent and unique")
check(flow::LEVEL==10 && $decisions.map { |e| e[0] }==[:PATRAT,:PATRAT,:PURRLOIN,:PURRLOIN],
      "two confirmed trainers must be distinct and retried in sequence")
check($decisions[0][1]==[:TACKLE,:LEER,:BITE,:BIDE] &&
      $decisions[2][1]==[:SCRATCH,:GROWL,:ASSIST,:SANDATTACK],"wrong move labels")
puts "UNOVA_UN03_DREAMYARD_RESCUE_ROSTERS_AND_SEQUENCE_SOURCE_ONLY"
