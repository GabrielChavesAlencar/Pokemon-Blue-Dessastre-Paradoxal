require "json"
require "ostruct"
class PokemonGlobalMetadata; end
module BlueRegionData
  REGISTRY=JSON.parse(File.read("site/public/data/regions.json"))
end
module GameData
  module Item
    Entry=Struct.new(:key) do
      def is_key_item?; key; end
    end
    def self.try_get(key)
      return nil unless $gear_catalog && key==:UNOVA_QA_C_GEAR
      Entry.new(true)
    end
  end
end
require_relative "../../scripts/battle_polish/Regions"
require_relative "un03_kanto_fennel_cut"
require_relative "un03_kanto_dreamyard_cut_event"
require_relative "un03_fennel_followup"
GiftBag=Struct.new(:quantity_,:capacity) do
  def quantity(_); quantity_; end
  def add(_,n)
    return false if quantity_+n>capacity
    self.quantity_+=n
    true
  end
end
def check(ok,message)
  raise message unless ok
end
f=BlueUnovaFennelFollowup
state=BlueRegions.new_state("UNOVA")
$PokemonGlobal=PokemonGlobalMetadata.new
$PokemonGlobal.blue_regions=state
$game_map=OpenStruct.new(map_id:4066)
$game_player=OpenStruct.new(x:8,y:15,direction:8)
$bag=GiftBag.new(0,0)
$gear_catalog=true
check(BlueRegions.award(state,"UNOVA","TRIO"),"could not award scratch Trio")
marks=[BlueUnovaFennelCut::LOCAL_EVENT,BlueUnovaDreamyardCut::CUT]
state.fetch("field_events")["UNOVA"]=marks.dup
before=Marshal.dump(state)
check(!f.collect_c_gear && Marshal.dump(state)==before && $bag.quantity_==0,"early delivery")
marks<<f::RESCUED
state.fetch("field_events")["UNOVA"]=marks.dup
check(!f.collect_c_gear && state["field_events"]["UNOVA"]==marks,"full bag consumed return")
$bag.capacity=2
[[4018,8,15],[4066,8,14]].each do |m,x,y|
  $game_map.map_id=m
  $game_player.x,$game_player.y=x,y
  check(!f.collect_c_gear,"delivery away from Fennel")
end
$game_map.map_id=4066
$game_player.x,$game_player.y=8,15
state["current"]="KANTO"
check(!f.collect_c_gear,"delivery outside region")
state["current"]="UNOVA"
$gear_catalog=false
check(!f.collect_c_gear && state["field_events"]["UNOVA"]==marks,"unregistered item advanced story")
$gear_catalog=true
check(f.collect_c_gear && $bag.quantity_==1 && !f.collect_c_gear,"delivery not unique")
$PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
check(!f.collect_c_gear && $bag.quantity_==1,"reloaded state repeated C-Gear")
check($PokemonGlobal.blue_regions["field_events"]["UNOVA"]==marks+[f::GEAR_DELIVERED],"existing flags changed")
puts "UNOVA_UN03_FENNEL_FOLLOWUP_C_GEAR_SOURCE_ONLY"
