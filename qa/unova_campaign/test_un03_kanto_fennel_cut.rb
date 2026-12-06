# Standalone Ruby source test: real Regions policy, stand-ins for the engine.
require "json"
require "ostruct"
class PokemonGlobalMetadata; end
module BlueRegionData
  REGISTRY=JSON.parse(File.read("site/public/data/regions.json"))
end
module GameData
  module Item
    def self.try_get(key)
      key==:HM01 ? Struct.new(:move).new(:CUT) : nil
    end
  end
end
require_relative "../../scripts/battle_polish/Regions"
require_relative "un03_kanto_fennel_cut"
Box=Struct.new(:amount,:capacity) do
  def quantity(_); amount; end
  def add(_,n)
    return false if amount+n>capacity
    self.amount+=n
    true
  end
end
Mon=Struct.new(:eligible,:down,:egg) do
  def compatible_with_move?(move); eligible && move==:CUT; end
  def fainted?; down; end
  def egg?; egg; end
end
def check(x, msg)
  raise msg unless x
end
f=BlueUnovaFennelCut
state=BlueRegions.new_state("UNOVA")
$PokemonGlobal=PokemonGlobalMetadata.new
$PokemonGlobal.blue_regions=state
$game_map=OpenStruct.new(map_id:4066)
$game_player=OpenStruct.new(x:8,y:15,direction:6)
$bag=Box.new(0,0)
helper=Mon.new(true,false,false)
$player=OpenStruct.new(party:[helper])
check(!f.fennel_receive,"Fennel grants before winning Trio")
check(BlueRegions.award(state,"UNOVA","TRIO"),"real region service rejected badge")
check(!f.fennel_receive && !state["field_events"].key?("UNOVA"),"full bag grants authorization")
$bag.capacity=4
$game_player.x=9
check(!f.fennel_receive && $bag.amount==0,"remote Fennel grants authorization")
$game_player.x=8
state["current"]="KANTO"
check(!f.fennel_receive && $bag.amount==0,"foreign region grants authorization")
state["current"]="UNOVA"
$game_map.map_id=4018
$game_player.x,$game_player.y=17,12
$bag.amount=1
check(!f.tree_allowed?(helper),"inventory alone authorizes Cut")
$game_map.map_id=4066
$game_player.x,$game_player.y=8,15
$bag.amount=0
check(f.fennel_receive && $bag.amount==1 && !f.fennel_receive,"Fennel gift is not unique")
$PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(state))
check(!f.fennel_receive && $bag.amount==1,"reload repeated gift")
$game_map.map_id=4018
$game_player.x,$game_player.y=17,12
check(f.tree_allowed?(helper),"eligible Pokémon cannot cut after reload")
$PokemonGlobal.blue_regions["achievements"]["UNOVA"].clear
check(!f.tree_allowed?(helper),"local event cannot replace Trio")
check(BlueRegions.award($PokemonGlobal.blue_regions,"UNOVA","TRIO"),"cannot restore scratch badge")
check(!f.tree_allowed?(Mon.new(true,false,false)),"not-in-party Pokémon can cut")
[[:eligible,false],[:down,true],[:egg,true]].each do |key,v|
  saved=helper[key];helper[key]=v
  check(!f.tree_allowed?(helper),"invalid Pokémon can cut")
  helper[key]=saved
end
$game_player.direction=4
check(!f.tree_allowed?(helper),"Cut works facing away")
$game_player.direction=6
$bag.amount=0
check(!f.tree_allowed?(helper),"missing HM still allows Cut")
$PokemonGlobal.blue_regions=BlueRegions.new_state("UNOVA")
check(BlueRegions.award($PokemonGlobal.blue_regions,"UNOVA","TRIO"),"badge for preexisting HM")
$game_map.map_id=4066
$game_player.x,$game_player.y=8,15
$bag.amount=1
check(f.fennel_receive && $bag.amount==1 && !f.fennel_receive,"existing HM was duplicated")
puts "UNOVA_UN03_FENNEL_HM01_AUTHORIZATION_SOURCE_ONLY"
