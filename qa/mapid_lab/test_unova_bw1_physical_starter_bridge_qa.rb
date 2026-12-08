# No real game, saves, source downloads or mounted assets.
require_relative "unova_bw1_physical_starter_bridge_qa"
require_relative "unova_windows_physical_gift"

# Reuse the actual regional receipt recorder and the exact two Unova additions
# used by the previously verified Windows QA prologue.
path=File.expand_path("../../scripts/mapid_windows/RegionalStartRuntime.rb",__dir__)
source=File.read(path,encoding:"utf-8")
edits={
  '"SINNOH" => (3000...4000)}.freeze'=>'"SINNOH" => (3000...4000), "UNOVA" => (4000...5000)}.freeze',
  '"SINNOH"=>[:TURTWIG,:CHIMCHAR,:PIPLUP].freeze}.freeze'=>'"SINNOH"=>[:TURTWIG,:CHIMCHAR,:PIPLUP].freeze, "UNOVA"=>[:SNIVY,:TEPIG,:OSHAWOTT].freeze}.freeze'
}
edits.each do |old,new|
  raise "hosted Unova receipt renderer changed" unless source.scan(old).size==1
  source=source.sub(old,new)
end
eval(source,TOPLEVEL_BINDING,path)

module BlueRegionStart
  def self.select_and_prepare; end
  def self.with_new_game; end
end
module BlueRegions
  def self.snapshot; $PokemonGlobal.blue_regions; end
end
module GameData
  module Species
    def self.get(id); Struct.new(:name).new(id.to_s); end
  end
end
Pokemon=Struct.new(:species,:level)
class DexQA
  attr_reader :owned
  def initialize; @owned=[]; end
  def register(_); end
  def set_owned(id); @owned << id; end
end
class InterpreterQA
  def initialize(id); @event_id=id; end
  def running?; true; end
end
def pbMapInterpreter; $fixture_runner; end
def _INTL(line); line; end
def BlueUnovaMapIDPhysicalGift.pbMessage(*)
  $prompt_count+=1
  $input.call
end
Bridge=BlueUnovaBW1PhysicalStarterBridgeQA
Rec=BlueMapIDLabRegionalStart
def need(ok,note)
  raise note unless ok
end
def reset(id=2,history=nil)
  $PokemonGlobal=Struct.new(:blue_regions).new(
    {"version"=>1,"initial"=>"UNOVA","current"=>"UNOVA",
     Bridge::PROLOGUE=>Bridge::PENDING.dup,"other_metadata"=>"preserved"})
  $PokemonGlobal.instance_variable_set(Bridge::BW1,history) if history
  cmd=Struct.new(:code,:parameters).new(355,["BlueUnovaMapIDPhysicalGift.play"])
  event=Struct.new(:x,:y,:trigger,:list).new(8,5,0,[cmd])
  $game_map=Struct.new(:map_id,:events).new(4000,{2=>event})
  $game_player=Struct.new(:x,:y,:direction).new(8,6,8)
  $player=Struct.new(:party,:pokedex).new([],DexQA.new)
  $fixture_runner=InterpreterQA.new(id)
  $prompt_count=0
  $input=-> { 1 }
end
def record
  $PokemonGlobal.instance_variable_get(Bridge::BW1)
end
def action
  Bridge.observe_action! { BlueUnovaMapIDPhysicalGift.play }
end
need(Rec.enable!,"actual prologue recorder disabled")
Bridge::SPECIES.each_with_index do |mon,i|
  original={"UNRELATED_BW1"=>true}
  reset(2,original)
  $input=-> { i }
  need(action && record==original.merge(Bridge::CHOSEN=>mon.to_s,Bridge::GIFT_DONE=>true) &&
       original=={"UNRELATED_BW1"=>true} && $player.party.map(&:species)==[mon] &&
       $player.pokedex.owned==[mon] && $PokemonGlobal.blue_regions["other_metadata"]=="preserved" &&
       !record.key?("UNOVA_U07_MOM_XTRANSCEIVER"),"same-call legitimate receipt did not bridge")
  need(!action && $prompt_count==1,"repeated or prompted despite a completed receipt")
end
reset(2,{"UNOVA_BW1_CHOSEN_STARTER"=>"SNIVY","UNOVA_U07_STARTER_GIFT"=>true})
historical=record
need(!action && record.equal?(historical) && $prompt_count==0 && $player.party.empty?,
     "existing historical BW1 choice or reward changed")
reset(2,{Bridge::CHOSEN=>nil})
need(!action && record=={Bridge::CHOSEN=>nil} && $prompt_count==0,"corrupt choice was overwritten")
reset(3)
need(!action && record.nil? && $prompt_count==0,"wrong interpreter event witnessed")
reset
$game_map.map_id=4001
need(!action && record.nil? && $prompt_count==0,"wrong map witnessed")
reset
$game_player.direction=2
need(!action && record.nil? && $prompt_count==0,"wrong approach witnessed")
reset
$PokemonGlobal.blue_regions["current"]="DECADES"
need(!action && record.nil? && $prompt_count==0,"visitor/foreign region granted a starter")
reset
$PokemonGlobal.blue_regions[Bridge::PROLOGUE]={"version"=>1,"region"=>"UNOVA","starter"=>"TEPIG","phase"=>"starter_received"}
need(!action && record.nil? && $prompt_count==0,"persisted receipt falsely inferred a physical action")
reset
$input=-> { 3 }
need(!action && record.nil? && $player.party.empty? && Rec.prologue_pending?("UNOVA"),
     "cancel accidentally granted or mirrored")
reset
$input=-> { $game_player.x=9; 1 }
need(!action && record.nil? && $player.party.empty?,"choice changed the original physical context")
reset
need(!Bridge.observe_action! {
  wrong=Pokemon.new(:PIKACHU,5)
  $player.party << wrong
  need(!Rec.record_prologue_starter!("UNOVA",wrong),"the trusted recorder accepted wrong species")
} && record.nil?,"out-of-event or wrong species recorded")
reset
need(!Bridge.observe_action! {
  proper=Pokemon.new(:TEPIG,5)
  $player.party << proper
  need(Rec.record_prologue_starter!("UNOVA",proper),"isolated recorder bypass control did not run")
} && record.nil?,"accepted the genuine-looking receipt without the actual gift call")
reset
need(!Bridge.observe_action! {
  $PokemonGlobal.blue_regions[Bridge::PROLOGUE]={"version"=>1,"region"=>"UNOVA","starter"=>"TEPIG","phase"=>"starter_received"}
} && record.nil?,"accepted fabricated receipt from exact physical coordinates")
puts "UNOVA_BW1_PHYSICAL_STARTER_BRIDGE_QA_ONLY variants=3 single_use=1 negative_controls=11 native=0 XTRANSCEIVER=blocked"
