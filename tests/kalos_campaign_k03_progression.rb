# Exercise real campaign handlers with instrumented UI, party and battle boundaries.
require "json"
require "tmpdir"
require "fileutils"
ROOT = File.expand_path("..", __dir__)
class PokemonGlobalMetadata; end
module BlueRegionData
  REGISTRY = JSON.parse(File.read(File.join(ROOT, "site/public/data/regions.json")))
end
require_relative "../scripts/battle_polish/Regions"
require_relative "../scripts/regions/KalosOpeningStory"
require_relative "../scripts/regions/KalosOpeningBattle"
require_relative "../scripts/regions/KalosPostViola"
module GameData
  class Species
    def self.try_get(id); Struct.new(:name).new(id.to_s); end
  end
  class Item
    def self.try_get(id); id == :TM83 ? Struct.new(:move).new($tm_move) : nil; end
  end
end
module TrainerBattle
  def self.start(*args)
    $fights << args
    pending,$battle_hook=$battle_hook,nil
    pending.call if pending
    $win
  end
end
Pokemon = Struct.new(:species,:egg,:fainted) do
  def egg?; egg; end
  def fainted?; fainted; end
end
Player = Struct.new(:party,:badges)
Command=Struct.new(:code,:parameters)
Event=Struct.new(:id,:name,:map_id,:x,:y,:list)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
def physical(action, legacy_id=nil)
  high,id,name,x,y=BlueKalosOpening::OPENING_CONTACTS.fetch(action)
  map_id=legacy_id || high
  list=[Command.new(355,["BlueKalosOpening.#{action}"]),Command.new(0,[])]
  ev=Event.new(id,name,map_id,x,y,list)
  $game_map=Map.new(map_id,{id=>ev})
  $game_player=Actor.new(ev)
  ev
end
def physical_viola(alias_id=nil)
  high,id,name,x,y=BlueKalosOpeningBattle::VIOLA_CONTACT
  map_id=alias_id || high
  list=[Command.new(355,["BlueKalosOpeningBattle.viola"]),Command.new(0,[])]
  event=Event.new(id,name,map_id,x,y,list)
  $game_map=Map.new(map_id,{id=>event})
  $game_player=Actor.new(event)
  event
end
def _INTL(text,*); text; end
def pbMessage(text, options=nil, *)
  $messages << text
  $dialogue_hook.call(text) if $dialogue_hook
  options ? $pick : nil
end
def pbConfirmMessage(*)
  $confirm_hook.call if $confirm_hook
  $confirm
end
def pbAddPokemonSilent(id, level)
  $adds << [id,level]
  return false unless $accept
  $player.party << Pokemon.new($misdeliver || id,false,false) unless $silent_no_add
  true
end
def pbReceiveItem(id, quantity=1)
  $claims << [id,quantity]
  return false unless $accept
  $bag[id] += quantity
  true
end
def check(ok, label)
  raise label unless ok
end
def setup(region)
  $PokemonGlobal = PokemonGlobalMetadata.new
  $PokemonGlobal.blue_regions = BlueRegions.new_state(region)
  $player = Player.new([],Array.new(8,true))
  $adds=[]; $fights=[]; $messages=[]; $claims=[]
  $game_map=nil; $game_player=nil; $dialogue_hook=nil; $confirm_hook=nil; $battle_hook=nil
  $silent_no_add=false; $misdeliver=nil
  $bag=Hash.new(0); $pick=0; $confirm=true; $accept=true; $win=false; $tm_move=:INFESTATION
  $PokemonGlobal.blue_regions
end
opening = BlueKalosOpening
battle = BlueKalosOpeningBattle
post = BlueKalosPostViola
producer=File.read(File.join(ROOT,"scripts/regions/kalos_opening_story_events.py"))
areas={mother:"TERREO",aquacorde_plaza:"AQUACORDE"}
pin=JSON.parse(File.read(File.join(ROOT,"qa/kalos_campaign/k03_opening_mapid_slice.json")))
opening::OPENING_CONTACTS.each do |kind,(mid,num,name,x,y)|
  area=areas.fetch(kind)
  segment=producer.split("STORY = {",2).last.split("MARKERS",2).first
  line=segment.split("\"#{area}\":",2).last.split(/^    "[A-Z0-9_]+":/,2).first
  check(pin.fetch("map_ids").fetch(area)==mid &&
        line.scan("(#{num}, \"#{name}\", (#{x}, #{y}), \"#{kind}\")").length==1,
        "authored opening event/map disagrees with fixture")
end
battle_data=File.read(File.join(ROOT,"scripts/regions/kalos_opening_battle_data.py"))
mid,num,name,x,y=battle::VIOLA_CONTACT
check(pin.fetch("map_ids").fetch("GINASIO")==mid &&
      battle_data.include?("VIOLA_EVENT = (#{num}, (#{x}, #{y}))") &&
      battle_data.include?("rows.append((number, point, \"#{name}\", \"viola\"))"),
      "Viola authored callback or pinned gym identity changed")
Dir.mktmpdir("kalos-k03-source") do |fixture|
  Dir.chdir(fixture) do
    [:CHESPIN,:FENNEKIN,:FROAKIE].each_with_index do |species, pick|
      s=setup("KALOS")
      before=$player.badges.dup
      s["achievements"]["JOHTO"]=["HIVE"]
      check(!opening.route2_open? && !post.r04_open? &&
            !opening.mother && !opening.aquacorde_plaza && $adds.empty?, "missing event advanced opening")
      physical(:mother)
      check(opening.mother && !opening.route2_open?, "gate before Letter")
      physical(:aquacorde_plaza)
      $pick=3
      check(!opening.aquacorde_plaza && $adds.empty?, "decline selected a starter")
      $pick=pick; $confirm=false
      check(!opening.aquacorde_plaza && $adds.empty?, "unconfirmed starter")
      $confirm=true
      check(opening.aquacorde_plaza && $adds==[[species,5]] &&
            opening.flags["starter"]==species.to_s, "selected wrong starter")
      check(!opening.aquacorde_plaza && $adds.length==1 && !opening.route2_open?, "duplicate starter/premature gate")
      check(!opening.mother && !opening.route2_open?, "plaza duplicated mother event")
      physical(:mother)
      check(opening.mother && opening.route2_open? && opening.mother, "Letter state did not persist")
      physical(:aquacorde_plaza)
      check(!opening.aquacorde_plaza && $adds.length==1, "repeat plaza added starter")
      $player.party.first.fainted=true
      check(!opening.route2_open? && !opening.route2_supplies, "fainted party crossed")
      $player.party.first.fainted=false
      $accept=false
      check(!opening.route2_supplies && $bag[:POKEBALL]==0, "full bag erroneously rewarded")
      $accept=true
      check(opening.route2_supplies && !opening.route2_supplies && $bag[:POKEBALL]==10, "duplicate/missing Route 2 gift")
      check($player.badges==before && s["achievements"]=={"JOHTO"=>["HIVE"]}, "mutated foreign badges")
    end
    s=setup("KALOS")
    local=opening.flags
    e=physical(:aquacorde_plaza,5001)
    check(!opening.aquacorde_plaza && $adds.empty?, "copied high-ID map granted a starter")
    e=physical(:aquacorde_plaza)
    $game_player.event=e.dup
    check(!opening.aquacorde_plaza && $adds.empty?, "copied event granted a starter")
    e=physical(:aquacorde_plaza)
    e.list[0].parameters=["BlueKalosOpening.route2_supplies"]
    check(!opening.aquacorde_plaza && $adds.empty?, "replaced active page granted a starter")
    physical(:aquacorde_plaza,913)
    $player.party=[Pokemon.new(:TOTODILE,false,false)]
    check(!opening.aquacorde_plaza && !local["letter_received"] && $adds.empty?,
          "new Kalos origin skipped starter due to foreign party")
    $player.party.clear
    $dialogue_hook=->(_) { $game_player=$game_player.dup }
    check(!opening.aquacorde_plaza && $adds.empty?, "stale menu granted starter")
    $dialogue_hook=nil
    physical(:aquacorde_plaza,913)
    $confirm_hook=-> { $game_map=$game_map.dup }
    check(!opening.aquacorde_plaza && $adds.empty?, "stale confirmation granted starter")
    $confirm_hook=nil
    physical(:aquacorde_plaza,913)
    $silent_no_add=true
    check(!opening.aquacorde_plaza && !local.key?("starter") && !local["letter_received"] &&
          $player.party.empty?, "truthy native response without custody advanced")
    $silent_no_add=false
    $dialogue_hook=->(s) { $game_player=$game_player.dup if s.include?("pediu") }
    check(!opening.aquacorde_plaza && local["starter"]=="CHESPIN" && !local["letter_received"],
          "stale letter dialogue advanced despite valid starter")
    $dialogue_hook=nil
    physical(:aquacorde_plaza,913)
    count=$adds.size
    check(opening.aquacorde_plaza && $adds.size==count, "return to plaza duplicated starter")
    physical(:mother)
    $dialogue_hook=->(_) { $game_player=$game_player.dup }
    check(!opening.mother && !local["letter_delivered"] && !opening.route2_open?, "stale mother granted passage")
    $dialogue_hook=nil
    physical(:mother)
    check(opening.mother && opening.route2_open?, "prior legitimate starter/letter could not resume")

    s=setup("JOHTO")
    visitor=Pokemon.new(:TOTODILE,false,false); $player.party=[visitor]
    check(!opening.aquacorde_plaza && !battle.viola && !post.r04_open?, "left Kalos but kept progression")
    s["current"]="KALOS"
    physical(:aquacorde_plaza)
    check(opening.aquacorde_plaza,"visitor plaza rejected original partner")
    physical(:mother)
    check(opening.mother && $player.party==[visitor] &&
          $player.party.first.equal?(visitor) && $adds.empty?, "visitor team replaced")
    physical_viola
    check(!post.r04_open? && !battle.viola && $fights.empty?, "battle without readiness")
    FileUtils.mkdir_p("Data")
    File.write(battle::READY_FILE,"WRONG")
    check(!battle.viola && $fights.empty?, "bad marker accepted")
    File.rename(battle::READY_FILE,"Data/marker-target.txt")
    File.write("Data/marker-target.txt",battle::READY_VALUE)
    File.symlink("marker-target.txt",battle::READY_FILE)
    check(!battle.viola && $fights.empty?, "symlink readiness accepted")
    File.unlink(battle::READY_FILE)
    File.write(battle::READY_FILE,battle::READY_VALUE)
    $win=true
    physical_viola(5008)
    check(!battle.viola && !post.r04_open? && $fights.empty?, "same role copied outside real Gym")
    wrong=physical_viola
    wrong.list[0].parameters=["BlueKalosOpeningBattle.trainer(:Austin)"]
    check(!battle.viola && $fights.empty?, "wrong Viola event page initiated battle")
    original=physical_viola
    $game_player.event=original.dup
    check(!battle.viola && $fights.empty?, "non-physical Viola event clone started battle")
    physical_viola
    $dialogue_hook=->(_) { $game_player=$game_player.dup }
    check(!battle.viola && !post.r04_open? && $fights.empty?, "stale introduction spent a battle")
    $dialogue_hook=nil
    physical_viola
    $battle_hook=-> { $game_map=$game_map.dup }
    check(!battle.viola && $fights.size==1 && !post.r04_open? &&
          !opening.flags.key?("viola_defeated"), "stale win granted BUG and R04")
    $fights.clear
    $win=false
    physical_viola(918)
    check(!battle.viola && !post.r04_open? && !opening.flags.key?("viola_defeated"),
          "loss awarded Viola's badge")
    $win=true; $tm_move=:SOMETHING_ELSE
    physical_viola
    $dialogue_hook=->(line) {
      check(!battle.viola,"reentrant Viola dialogue accepted") if line.include?("guardar")
    }
    before=$player.badges.dup
    check(battle.viola && post.r04_open? && opening.flags["viola_defeated"]==true &&
          s["achievements"]=={"KALOS"=>["BUG"]} && $player.badges==before &&
          $claims.empty?, "win or shared TM behavior changed")
    $dialogue_hook=nil
    check($fights==Array.new(2,[:BLUE_KALOS_VIOLA,"Viola",0]), "Viola/variant not exact")
    $tm_move=:INFESTATION; $accept=false
    check(!battle.viola && !opening.flags.key?("viola_tm83_received"), "full bag set a receipt")
    $accept=true
    physical(:mother)
    check(!battle.viola && $bag[:TM83]==0,"TM unlocked from different map")
    physical_viola(918)
    check(battle.viola && !battle.viola && $bag[:TM83]==1 && $fights.length==2,
          "TM retry duplicated item or battle")
    # In-memory serialization only. Never open/read a game or user's save.
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(s))
    check(post.r04_open? && !battle.viola && $bag[:TM83]==1, "roundtrip lost badge/reward state")
  end
end
puts "KALOS_K03_SOURCE_PROGRESSION_OK starters=3 authored_aquacorde_and_mother=true stale_or_missing_denied=true letter=once route2_reward=once visitor=unchanged viola=physical_contact_loss_and_win stale_award=denied bug=scoped tm=guarded_retry"
