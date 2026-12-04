# Isolated test objects only. No mounted binding, Game.exe, saves or map binaries.
require "json"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata
  attr_accessor :blue_regions
end
module Settings
  MAX_PARTY_SIZE=6
end
module GameData
  class Species
    def self.try_get(id); id if %w[PIKACHU XERNEAS YVELTAL].include?(id.to_s); end
  end
end
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosFlareHQ
  def self.flags; BlueKalosOpening.flags; end
  def self.perimeter_clear?; !!(flags && $sealed_prereqs); end
end
require_relative "../scripts/regions/KalosLeagueDiantha"
require_relative "../scripts/regions/KalosLeagueHall"
require_relative "../scripts/regions/KalosFlareLegendary"
Mon=Struct.new(:species)
Player=Struct.new(:party,:unknown_capacity) do
  def party_full?; unknown_capacity ? nil : party.length>=6; end
end
Container=Struct.new(:slots) do
  def maxBoxes; 1; end
  def maxPokemon(_); slots.length; end
  def [](_,i); slots[i]; end
end
Storage=Struct.new(:container) do
  def getCurrentStorage; container; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
def check(ok,label); raise label unless ok; end
def setup
  $PokemonGlobal=PokemonGlobalMetadata.new
  $PokemonGlobal.blue_regions={"version"=>1,"current"=>"KALOS","leagues"=>[]}
  $player=Player.new([Mon.new(:PIKACHU)],false)
  $PokemonStorage=Storage.new(Container.new([nil,nil]))
  $sealed_prereqs=true
  # Non-production fixture, not an ID reservation or authored place.
  $binding={"site_key"=>"synthetic_k11_fixture","map_id"=>5990,"event_id"=>123,
            "event_name"=>"TEST_K11_CONTACT","x"=>12,"y"=>10}
  event=Event.new(123,"TEST_K11_CONTACT",5990,12,10)
  $game_map=Map.new(5990,{123=>event})
  $game_player=Actor.new(event)
  BlueKalosOpening.flags
end
legend=BlueKalosFlareLegendary
local=setup
check(!legend.choose("XERNEAS") && legend.species_here.nil? && !local.key?(legend::KEY),
      "missing production binding created story state")
module BlueKalosFlareLegendarySite
  def self.verified_binding; $binding; end
end
choices=legend::SPECIES
choices.each do |primary|
  secondary=legend.other(primary)
  local=setup
  $sealed_prereqs=false
  check(!legend.choose(primary) && !local.key?(legend::KEY),"perimeter bypass")
  $sealed_prereqs=true
  authored_actor=$game_player
  $game_player=Actor.new(authored_actor.event.dup)
  check(!legend.choose(primary)&& !local.key?(legend::KEY),"wrong physical event selected species")
  $game_player=authored_actor
  check(!legend.choose("MEWTWO") && legend.choose(primary) && !legend.choose(secondary) &&
        legend.species_here==primary && !legend.begin_attempt(Mon.new(secondary)),
        "choice changed, invalid species accepted, or other legendary spawned at climax")
  row=legend.record(local)
  # An already owned same-species Pokémon is not the watched capture.
  $player.party << Mon.new(primary)
  first=Mon.new(primary)
  ticket=legend.begin_attempt(first)
  check(ticket && legend.authorize_native(ticket) && !legend.authorize_native(ticket) &&
        !legend.begin_attempt(Mon.new(primary)), "ticket reentered or duplicate authorized")
  $player.party << first
  check(legend.finish_attempt(ticket,4)==:captured && row["climax"]==primary &&
        row["revisit"].nil? && legend.finish_attempt(ticket,4)==:unbound &&
        legend.species_here.nil?,"climax did not record exact party instance exactly once")
  # A global/regional marker from elsewhere is not the same-attempt Hall archive.
  $PokemonGlobal.blue_regions["leagues"]=%w[DECADES JOHTO KALOS]
  local["fake_no_hall"]=true
  check(legend.species_here.nil?, "another League/global completion unlocked revisit")
  local[BlueKalosLeagueHall::ARCHIVE]={"schema"=>1,"source"=>"wrong","az_native_win"=>true,
    "party"=>[{"species"=>"PIKACHU","form"=>0,"level"=>30}]}
  check(legend.species_here.nil?, "invalid Hall unlocked second species")
  local[BlueKalosLeagueHall::ARCHIVE]["source"]=BlueKalosLeagueHall::SOURCE
  local[BlueKalosLeagueHall::ARCHIVE]["az_native_win"]=false
  # A durable Hall archive works independently of current attempt and AZ.
  check(!local.key?("kalos_league_attempt_v1") && legend.species_here==secondary,
        "real local Hall archive still depended on AZ or active League attempt")
  physical_map=$game_map; physical_actor=$game_player
  another=Event.new(123,"TEST_K11_CONTACT",5991,12,10)
  $game_map=Map.new(5991,{123=>another}); $game_player=Actor.new(another)
  check(legend.species_here.nil? && !legend.begin_attempt(Mon.new(secondary)),
        "different site used same event number to grant second")
  $game_map=physical_map; $game_player=physical_actor
  first_box=$PokemonStorage.container
  next_mon=Mon.new(secondary)
  ticket=legend.begin_attempt(next_mon)
  check(ticket && legend.authorize_native(ticket),"same site could not start revisit")
  first_box.slots[0]=next_mon
  check(legend.finish_attempt(ticket,4)==:captured &&
        row["revisit"]==secondary && legend.species_here.nil? &&
        !legend.begin_attempt(Mon.new(primary)) && !legend.begin_attempt(Mon.new(secondary)) &&
        !legend.choose(primary) && row["climax"]==primary,
        "second did not use same storage instance or could repeat with a new choice")
end

matrix=JSON.parse(File.read(File.join(ROOT,"qa/kalos_campaign/k11_capture_acceptance.json")))
matrix.fetch("cases").each do |case_row|
  local=setup
  check(legend.choose("XERNEAS"),"fixture could not choose")
  state=legend.record(local)
  input=case_row.fetch("patch")
  label=case_row.fetch("name")
  expected=case_row.fetch("expected")
  if input["party_free"].nil? && input.key?("party_free")
    $player.unknown_capacity=true
  elsif input["party_free"]==0
    $player.party=Array.new(6) { Mon.new(:PIKACHU) }
  end
  if input["box_free"]==0
    $PokemonStorage.container.slots=Array.new(2) { Mon.new(:PIKACHU) }
  end
  foe=Mon.new(:XERNEAS)
  ticket=legend.begin_attempt(foe)
  if expected.start_with?("blocked")
    check(ticket.nil? && state["climax"].nil? && legend.species_here=="XERNEAS",
          "fixture failed to keep blocked #{label}")
    next
  end
  check(ticket,"valid encounter context missing in #{label}")
  if input["capacity_rechecked_before_capture"]==false
    $player.party=Array.new(6) { Mon.new(:PIKACHU) }
    $PokemonStorage.container.slots=Array.new(2) { Mon.new(:PIKACHU) }
    check(!legend.authorize_native(ticket) && legend.finish_attempt(ticket,4)==:unbound &&
          state["climax"].nil? && legend.species_here=="XERNEAS",
          "changed capacity left permission active")
    next
  end
  check(legend.authorize_native(ticket),"native preflight fixture failed #{label}")
  result=input.fetch("result",4)
  if input["same_attempt"]==false
    $game_player=$game_player.dup
  end
  if result==4
    observed=(input["exact_encounter_instance"]==false) ? Mon.new(:XERNEAS) : foe
    quantity=input.fetch("owned_delta",1)
    locations=input.fetch("storage_destinations",1)
    if locations>0
      if $player.party_full?
        $PokemonStorage.container.slots[0]=observed if quantity>0
      else
        $player.party << observed if quantity>0
      end
      $PokemonStorage.container.slots[1]=observed if quantity>1 || locations>1
    end
  end
  actual=legend.finish_attempt(ticket,result)
  case expected
  when "qa_candidate_needs_native_proof"
    check(actual==:captured && state["climax"]=="XERNEAS",
          "isolated runtime did not record exact creature for #{label}")
  when "retry_capture_unverified","retry_wrong_context"
    check(actual==:review && state["pending_review"]=="climax" &&
          state["climax"].nil? && !legend.begin_attempt(Mon.new(:XERNEAS)),
          "ambiguous capture opened progress or enabled duplicate #{label}")
  else
    check(actual==:retry && state["climax"].nil? && state["revisit"].nil? &&
          state["pending_review"].nil? && legend.species_here=="XERNEAS",
          "noncapture did not permit retry with same choice: #{label}")
  end
end

local=setup
check(legend.choose("YVELTAL"),"bad final storage fixture")
mon=Mon.new(:YVELTAL)
ticket=legend.begin_attempt(mon)
check(ticket && legend.authorize_native(ticket),"valid storage identity missing")
$PokemonStorage.container=Container.new([mon,nil])
check(legend.finish_attempt(ticket,4)==:review && legend.record(local)["climax"].nil?,
      "replacement Box container granted capture")
puts "KALOS_K11_SOURCE_LEGENDARY_STATE_OK choices=2 first=chosen_once revisit=same_site_and_own_hall exact_party_or_box=required matrix=17 no_r18_activation"
