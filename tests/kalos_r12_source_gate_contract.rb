# Fixture-only exercise of the actual regional and Kalos Ruby contracts.
require "json"
require "tmpdir"
require "fileutils"

ROOT = File.expand_path("..", __dir__)
module BlueRegionData
  REGISTRY = JSON.parse(File.read(File.join(ROOT, "site/public/data/regions.json")))
  DECADES_VERIFIED = false
end
require_relative "../scripts/battle_polish/Regions"
require_relative "../scripts/battle_polish/RegionTravel"
require_relative "../scripts/battle_polish/RegionalPolicy"
require_relative "../scripts/regions/KalosTowerMega"
require_relative "../scripts/regions/KalosRoute12Surf"

module BlueRegionStart
  def self.kanto_integrated?; $fixture_install; end
end
module BlueCampaign
  def self.active?; true; end
end
module BlueBattleOptions
  def self.battle_area?; false; end
end
module BlueKalosOpening
  def self.regional_state; $PokemonGlobal.blue_regions; end
end
module BlueKalosReflection
  def self.flags; $local; end
end
module BlueKalosShalourTower
  def self.flags; $local; end
  def self.gym_open?; true; end
end
module TrainerBattle
  def self.start_core(*); raise "Contract must not execute a battle"; end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module GameData
  module Move
    def self.try_get(id); id if id == :SURF; end
  end
  module Item
    Entry = Struct.new(:id, :move) do
      def is_HM?; true; end
    end
    def self.try_get(id); Entry.new(id, $machine_move) if id == :HM03; end
    def self.exists?(id); !!try_get(id); end
  end
  module Species
    def self.try_get(id); id if id == :LAPRAS; end
  end
end
Pokemon = Struct.new(:species, :level) do
  def compatible_with_move?(move); self.species == :LAPRAS && move == :SURF; end
end
Player = Struct.new(:party) do
  def party_full?; party.size >= 6; end
end
Bag = Struct.new(:items) do
  def has?(item); items.include?(item); end
end
Command = Struct.new(:code, :parameters)
Evt = Struct.new(:id, :name, :map_id, :x, :y, :list)
Map = Struct.new(:map_id, :events)
Actor = Struct.new(:event, :x, :y) do
  def pbFacingEvent(strict); raise "no facing contract" unless strict; event; end
end
def _INTL(*p); p.first; end
def pbMessage(*)
  hook, $message_hook=$message_hook,nil
  hook.call if hook
end
def pbConfirmMessage(*)
  hook, $confirm_hook=$confirm_hook,nil
  hook.call if hook
  $confirm
end
def pbReceiveItem(item); $bag.items << item; true; end
def pbAddToPartySilent(pokemon); $player.party << pokemon; true; end
def require_check(text)
  raise text unless yield
end

F = BlueKalosRoute12Surf
state = BlueRegions.new_state("KALOS")
$PokemonGlobal = Struct.new(:blue_regions).new(state)
$local = { "shalour_korrina_won" => true }
$bag, $player = Bag.new([]), Player.new([])
$machine_move = :SURF
handset=JSON.parse(File.read(File.join(ROOT,"qa/kalos_campaign/k07_surf_handoff_mapid_slice.json")))
producer=File.read(File.join(ROOT,"scripts/regions/kalos_route12_surf.py"))
F::CONTACTS.each do |key,(mid,id,name,x,y,callback)|
  row=handset.fetch(key.to_s)
  require_check("handoff owner and event drifted") {
    row.fetch("map")["id"]==mid && row.fetch("event")==[id,name,x,y,callback] &&
      producer.include?("(#{id}, (#{x}, #{y}), \"#{name}\", \"#{callback}\")")
  }
end
def page(callback, mega=true)
  [Command.new(355,["BlueKalosRoute12Surf.#{callback}(#{mega})"]),Command.new(0,[])]
end
rival = Evt.new(1701, "KALOS_R12_RIVAL_SURF", 5140, 32, 12, page("give_hm"))
breeder = Evt.new(1701, "KALOS_R12_BREEDER", 5120, 4, 12, page("lapras"))
town, west = Map.new(5140, { 1701 => rival }), Map.new(5120, { 1701 => breeder })
$game_player = Actor.new(rival,32,13)
$game_map = town

Dir.mktmpdir("kalos-r12-contract") do |tmp|
  Dir.chdir(tmp) do
    FileUtils.mkdir("Data")
    File.write(F::READY_FILE, F::READY_VALUE)
    File.write(BlueKalosTowerMega::READY_FILE, BlueKalosTowerMega::READY_VALUE)
    require_check("no campaign audit should produce :native, not allow portal") {
      BlueRegionalPolicy.field_result(:SURF) == :native && !F.route_open?
    }
    $fixture_install = true
    require_check("without Rumble, the badge gate must stay shut") {
      BlueRegionalPolicy.field_result(:SURF) == :badge && !F.give_hm(true) && $bag.items.empty?
    }
    state["achievements"]["KALOS"] = ["RUMBLE"]
    require_check("Rumble cannot bypass required Tower Mega receipt") {
      !F.give_hm(true) && !F.route_open?(true) && $bag.items.empty?
    }
    $local[BlueKalosTowerMega::TRIAL_WIN] = true
    File.unlink(BlueKalosTowerMega::READY_FILE)
    require_check("a receipt cannot replace the actual ready marker in full composition") { !F.give_hm(true) && !F.route_open?(true) }
    File.write(BlueKalosTowerMega::READY_FILE, BlueKalosTowerMega::READY_VALUE)
    $machine_move = :FLY
    require_check("a wrong numeric HM must not be accepted") { !F.give_hm(true) && !F.route_open?(true) && $bag.items.empty? }
    $machine_move = :SURF
    require_check("requires genuine HM item, not just Rumble and Mega") {
      BlueRegionalPolicy.field_result(:SURF) == :hm && !F.route_open?(true)
    }
    $game_player.event = rival.dup
    require_check("must face exact registered event") { !F.give_hm(true) && $bag.items.empty? }
    $game_player.event = rival
    $game_map = Map.new(5119, { 1701 => rival })
    rival.map_id=5119
    require_check("R12 east cannot impersonate Shalour handoff") { !F.give_hm(true) && $bag.items.empty? }
    $game_map=town
    rival.map_id=5140
    require_check("a caller cannot weaken the compiled true Tower requirement") {
      !F.give_hm(false) && $bag.items.empty?
    }
    rival.list=page("lapras")
    require_check("a different event page cannot give the MO") { !F.give_hm(true) && $bag.items.empty? }
    rival.list=page("give_hm")
    $message_hook=-> { $game_player.x+=1 }
    require_check("position changed during the rival's dialogue") { !F.give_hm(true) && $bag.items.empty? }
    $game_player.x=32
    require_check("local HM must register and not duplicate") {
      F.give_hm(true) && F.route_open?(true) && !F.give_hm(true) && $bag.items == [:HM03] &&
        $local[F::HM_KEY] == "HM03"
    }
    $fixture_install = false
    require_check("missing audit must deny portal even with full local story and item") {
      BlueRegionalPolicy.field_result(:SURF) == :native && !F.route_open?(true)
    }
    $fixture_install = true
    $game_map = west
    $game_player.event = breeder
    $game_player.x, $game_player.y = 4, 13
    $confirm = false
    require_check("declining Lapras must not add party or receipt") { !F.lapras(true) && $player.party.empty? && !$local["r12_lapras_received"] }
    $confirm = true
    $player.party = Array.new(6) { Pokemon.new(:PIDGEY, 12) }
    require_check("Lapras gift must never overflow party or write to PC") { !F.lapras(true) && $player.party.size == 6 }
    $player.party.pop
    $confirm_hook=-> { $player.party[0]=$player.party[0].dup }
    require_check("party changed within the same array during confirmation") {
      !F.lapras(true) && $player.party.size==5 && !$local.key?("r12_lapras_received")
    }
    $confirm_hook=-> { $bag=Bag.new([:HM03]) }
    require_check("another bag replaced the original during confirmation") {
      !F.lapras(true) && $player.party.size==5 && !$local.key?("r12_lapras_received")
    }
    $confirm_hook=-> { breeder.list=page("lapras", false) }
    require_check("breeder phase changed before delivery") {
      !F.lapras(true) && $player.party.size==5 && !$local.key?("r12_lapras_received")
    }
    breeder.list=page("lapras")
    require_check("one compatible local Lapras after freeing a slot") {
      F.lapras(true) && !F.lapras(true) && $player.party.size == 6 &&
        $player.party.last.species == :LAPRAS && $local["r12_lapras_received"]
    }
  end
end
puts "KALOS_R12_REAL_SOURCE_GATE_AND_HM_CONTRACT_OK exact_map_pages=2 stale_dialog=1 weaker_tower_denied=1"
