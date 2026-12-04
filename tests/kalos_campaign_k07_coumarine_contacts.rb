# Source-only, no Game.exe. The predecessor context and native results here
# are fixtures, not proofs that Route 12 or the installed region are unlocked.
require "json"
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata; end
module BlueRegionData
  REGISTRY=JSON.parse(File.read(File.join(ROOT,"site/public/data/regions.json")))
end
require_relative "../scripts/battle_polish/Regions"
require_relative "../scripts/regions/KalosOpeningStory"
require_relative "../scripts/regions/KalosShalourTower"
module BlueKalosCoumarineRail
  def self.flags; BlueKalosOpening.flags; end
end
require_relative "../scripts/regions/KalosCoumarineGym"
GYM = BlueKalosCoumarineGym
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
Player=Struct.new(:party,:badges,:female) do
  def female?; female; end
end
class Member
  def egg?; false; end
  def fainted?; false; end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module TrainerBattle
  def self.start_core(*args)
    $fights << args
    $game_temp.battle_rules.clear
    pending,$on_battle=$on_battle,nil
    pending.call if pending
    $decision
  end
end
module GameData
  class Item
    def self.try_get(id)
      Struct.new(:move).new($move) if id==:TM86
    end
  end
end
def _INTL(s,*_); s; end
def setBattleRule(*rules); $game_temp.battle_rules[:fixture]=rules; end
def pbMessage(s)
  $messages << s
  $on_message.call(s) if $on_message
end
def pbReceiveItem(id)
  return false unless $space
  $received << id
  true
end
def check(ok, label); raise label unless ok; end
def face(key, override=nil)
  mapid,id,name,x,y=GYM::CONTACTS.fetch(key)
  mapid=override if override
  found=Event.new(id,name,mapid,x,y)
  $game_map=Map.new(mapid,{id=>found})
  $game_player=Actor.new(found)
  found
end

producer=File.read(File.join(ROOT,"scripts/regions/kalos_coumarine_gym.py"))
roles={rival:["COUMARINE_ALTA","rival"],west:["GINASIO_COUMARINE","latch(:west)"],
       east:["GINASIO_COUMARINE","latch(:east)"],ramos:["COUMARINE_COPA","ramos"]}
pin=JSON.parse(File.read(File.join(ROOT,"qa/kalos_campaign/k07_coumarine_mapid_slice.json")))
GYM::CONTACTS.each do |key, (mapid,id,name,x,y)|
  area,callback=roles.fetch(key)
  expected=producer.split('ACTIONS = {',2).last.split('def layouts',2).first
  body=expected.split("\"#{area}\":",2).last.split(/^    "[A-Z_]+":/,2).first
  check(pin.fetch("map_ids").fetch(area)==mapid &&
        body.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"#{callback}\")").length==1,
        "MapID or author event disagreed #{key}")
end
Dir.mktmpdir("kalos-k07-coumarine-source") do |sandbox|
  Dir.chdir(sandbox) do
    FileUtils.mkdir_p("Data")
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    local=BlueKalosOpening.flags
    local["starter"]="FENNEKIN"
    $player=Player.new([Member.new],Array.new(8,true),true)
    old_badges=$player.badges.dup
    $game_temp=Struct.new(:battle_rules).new({})
    $decision=1; $move=:GRASSKNOT; $space=false
    $fights=[]; $received=[]; $messages=[]
    face(:rival)
    check(!GYM.rival && $fights.empty?,"ready file bypass")
    File.write(GYM::READY_FILE,GYM::READY_VALUE)
    face(:rival,5038)
    check(!GYM.rival && $fights.empty?,"different high-map role granted rival")
    face(:west)
    check(!GYM.latch(:west) && !GYM.canopy_open?,"opened latch without rival")
    face(:rival)
    $on_message=->(_) { $game_player=$game_player.dup }
    check(!GYM.rival && $fights.empty?,"stale opening dialogue got to the battle")
    $on_message=nil
    face(:rival)
    $on_battle=-> { $game_map=$game_map.dup }
    check(!GYM.rival && !GYM.gym_open? && $fights.size==1,"stale native return counted rival")
    face(:rival,901) # Disposable low alias, allowed only for the actual event.
    $decision=1.0
    check(!GYM.rival && !GYM.gym_open?,"noninteger result counted")
    $decision=1
    check(GYM.rival && GYM.gym_open? && !GYM.rival &&
          $fights.last==[:BLUE_KALOS_COUMARINE_RIVAL_M,"Calem",
                         BlueKalosShalourTower::RIVAL_PARTY.fetch("FENNEKIN")],
          "legacy alias / exact rival roster or replay rule altered")
    wrong=face(:west)
    $game_player.event=wrong.dup
    check(!GYM.latch(:west),"event clone gained latch")
    face(:west).x+=1
    check(!GYM.latch(:west),"moved event gained latch")
    face(:west)
    check(!GYM.latch(:east) && GYM.latch(:west) && !GYM.latch(:west) &&
          !GYM.canopy_open?,"wrong/duplicate latch or one-sided canopy")
    face(:east)
    check(GYM.latch(:east) && GYM.canopy_open? && !GYM.latch(:east) &&
          !local["coumarine_chaise_won"] && !local["coumarine_twiggy_won"],
          "real dual latches no longer work without optional victories")
    face(:ramos,5056)
    check(!GYM.ramos && !GYM.plant_open?,"Ramos map collision, Plant offsite")
    face(:ramos)
    $on_battle=-> { $game_player=$game_player.dup }
    check(!GYM.ramos && !GYM.plant_open?,"stale arena result forced Plant")
    face(:ramos)
    $on_message=->(s) { $game_player=$game_player.dup if s.include?("Insígnia Planta é sua") }
    check(GYM.ramos && GYM.plant_open? && $received.empty? && !local["coumarine_tm86_received"],
          "post-award dialogue should not give TM off contact")
    $on_message=nil
    face(:ramos)
    check(!GYM.ramos && $received.empty?,"full bag grants TM")
    $space=true; $move=:SURF
    check(!GYM.ramos && $received.empty?,"wrong machine granted")
    $move=:GRASSKNOT
    count=$fights.size
    check(GYM.ramos && !GYM.ramos && ($fights.size==count) && $received==[:TM86] &&
          BlueRegions.local_achievements(state,"KALOS").count("PLANT")==1 &&
          $player.badges==old_badges,"TM retry should be exact, once, no rematch or foreign badge change")
  end
end
puts "KALOS_K07_SOURCE_COUMARINE_CONTACTS_OK roles=3 events=4 rival_latches_plant_tm86=true stale_or_relocated_denied=true no_r12_activation"
