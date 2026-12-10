# Ruby contract fixture: real source callbacks, explicitly fake RGSS, battle and world boundaries.
require "json"
require "fileutils"
Event = Struct.new(:id,:name,:x,:y,:pages)
Page = Struct.new(:trigger,:list)
Command = Struct.new(:code,:parameters)
Map = Struct.new(:events)
Player = Struct.new(:party,:full) do
  def party_full? = full
end
Partner = Struct.new(:is_egg,:is_fainted) do
  def egg? = is_egg
  def fainted? = is_fainted
end
Species = Struct.new(:name)
Trainer = Struct.new(:pokemon)

module TrainerBattle
  class << self
    attr_accessor :outcome, :calls
  end
  self.calls=[]
  def self.start(*tokens)
    calls << tokens
    outcome
  end
end
module GameData
  module Trainer
    class << self
      attr_accessor :record
    end
    def self.try_get(type, name, version)
      [type,name,version]==[:BLUE_KALOS_VIOLA, "Viola",0] ? record : nil
    end
  end
  module Item
    def self.try_get(_) = nil
  end
  module Species
    def self.try_get(id) = ::Species.new(id.to_s)
  end
end
module BlueRegions
  class << self
    attr_accessor :awards
  end
  self.awards=[]
  def self.known?(name) = name=="KALOS"
  def self.unlocked(_state) = ["KALOS"]
  def self.local_achievements(state, region) = state["achievements"].fetch(region, [])
  def self.award(state, region, badge)
    awards << [region,badge]
    (state["achievements"][region] ||= []) << badge
    true
  end
end
def _INTL(message, *values)
  values.each_with_index { |value,i| message=message.gsub("{#{i+1}}",value.to_s) }
  message
end
def pbMessage(_message, *args) = (args.empty? ? nil : $choice)
def pbConfirmMessage(_message) = $confirm
def pbAddPokemonSilent(species, level)
  $granted << [species,level]
  $supports_add
end
def load_data(path) = $world.fetch(path)
def need(result,message)
  raise message unless result
end
def reject(reason)
  begin
    yield
  rescue RuntimeError => error
    raise unless error.message.include?(reason)
  else
    raise "Expected refusal: #{reason}"
  end
end
def gates
  [BlueKalosPostViola.r04_open?,BlueKalosCamphrier.r05_open?,BlueKalosCamphrier.r06_open?]
end
need(ARGV.length==2 && File.expand_path(Dir.pwd).start_with?(File.realpath(ENV.fetch("RUNNER_TEMP"))+"/"),
     "Expected disposable contract fixture")
source, probe = ARGV
%w[KalosOpeningStory KalosOpeningBattle KalosPostViola KalosCamphrier].each { |rel| load File.join(source,rel+".rb") }
load probe
FileUtils.mkdir("Data")
state={"version"=>1, "current"=>"KALOS", "initial"=>"KALOS", "achievements"=>{}}
$PokemonGlobal=Struct.new(:blue_regions).new(state)
$player=Player.new([Partner.new(false,false)],false)
$choice=0
$confirm=false
$supports_add=false
$granted=[]
leader=Event.new(211,"KALOS_VIOLA",11,2,[Page.new(0,[Command.new(355,["BlueKalosOpeningBattle.viola"]),Command.new(0,[])])])
ids=((1..984).to_a+[1074,5008,5010,5071,5099,5109,5139]).to_h { |k| [k,true] }
$world={
  "Data/MapInfos.rxdata"=>ids,
  "Data/Map5008.rxdata"=>Map.new({1=>true,2=>true,3=>true}),
  "Data/Map5010.rxdata"=>Map.new({}),
  "Data/Map5099.rxdata"=>Map.new({}),
  "Data/Map5109.rxdata"=>Map.new({}),
}
counts=[42,2,2,1,20]
reject("20-door") { BlueMapIDKalosR04Admission.verify!([42,2,2,1,19]) }
$world["Data/Map5008.rxdata"].events[4]=true
reject("Santalune doors") { BlueMapIDKalosR04Admission.verify!(counts) }
$world["Data/Map5008.rxdata"].events.delete(4)
reject("5010/e211 not mounted") { BlueMapIDKalosR04Admission.verify!(counts) }
$world["Data/Map5010.rxdata"].events[211]=leader
reject("readiness provider") { BlueMapIDKalosR04Admission.verify!(counts) }
File.write(BlueKalosOpeningBattle::READY_FILE, BlueKalosOpeningBattle::READY_VALUE)
reject("Viola roster missing") { BlueMapIDKalosR04Admission.verify!(counts) }
GameData::Trainer.record=Trainer.new([{species: :SURSKIT,level:10,moves:[:QUICKATTACK,:BUBBLE,:WATERSPORT]},
                                     {species: :VIVILLON,level:12,moves:[:HARDEN,:INFESTATION,:TACKLE]}])
need(BlueMapIDKalosR04Admission.verify!(counts),"All exact Viola inputs should admit only the contract")
need(gates==[false,false,false] && !BlueKalosOpeningBattle.viola && TrainerBattle.calls.empty?,
     "No letter: real Viola handler must refuse to start")
local=BlueKalosOpening.flags
local["letter_delivered"]=true
TrainerBattle.outcome=false
need(!BlueKalosOpeningBattle.viola && gates==[false,false,false] && BlueRegions.awards.empty?,
     "Losing to Viola opened a gate")
TrainerBattle.outcome=true
need(BlueKalosOpeningBattle.viola && gates==[true,false,false] &&
     BlueRegions.awards==[["KALOS","BUG"]] && TrainerBattle.calls.take(2)==Array.new(2,[:BLUE_KALOS_VIOLA,"Viola",0]),
     "Exact Viola win did not award one BUG or affected later gates")
BlueKalosOpeningBattle.viola
need(BlueRegions.awards.size==1 && TrainerBattle.calls.size==2,
     "Repeated Viola action duplicated a win/reward")
need(!BlueKalosPostViola.sycamore && TrainerBattle.calls.size==2,
     "Missing Sycamore readiness failed open")
File.write(BlueKalosPostViola::READY_FILE, BlueKalosPostViola::READY_VALUE)
TrainerBattle.outcome=false
need(!BlueKalosPostViola.sycamore && !local.key?("sycamore_won") && gates==[true,false,false],
     "Sycamore loss opened route")
TrainerBattle.outcome=true
need(!BlueKalosPostViola.sycamore && local["sycamore_won"]==true && gates==[true,false,false] &&
     TrainerBattle.calls.last==[:BLUE_KALOS_SYCAMORE,"Sycamore",0],
     "Sycamore win without chosen Pokémon opened route")
$confirm=true
need(!BlueKalosPostViola.sycamore && !local.key?("sycamore_partner") && gates==[true,false,false],
     "Failed Pokémon award opened route")
$supports_add=true
need(BlueKalosPostViola.sycamore && local["sycamore_partner"]=="BULBASAUR" &&
     $granted.last==[:BULBASAUR,10] && gates==[true,true,false],
     "Installing chosen partner did not open only Route 5")
need(BlueKalosCamphrier.keeper && gates==[true,true,true],
     "Original keeper did not unlock Route 6 after the real prerequisite chain")
state["current"]="KANTO"
need(gates==[false,false,false] && !BlueKalosCamphrier.keeper,
     "Regional conditions wrongly passed outside Kalos")
puts "MAPID_KALOS_WINDOWS_R04_POSTLEGACY_PROVIDER_CONTRACT_OK "+JSON.generate(
  {provider_callbacks:"pinned Ruby",native_battle:false,native_mount:false,installed:false,
   legacy_doors:20,viola:[5010,211],sycamore:[5071,302],keeper:[5139,401],controls:"fake engine boundaries only"})
