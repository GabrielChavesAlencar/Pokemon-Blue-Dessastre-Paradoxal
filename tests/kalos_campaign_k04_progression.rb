# Local progression contracts; no engine, map mount or save files.
require "json"
require "tmpdir"
require "fileutils"
ROOT = File.expand_path("..", __dir__)
class PokemonGlobalMetadata; end
module BlueRegionData
  REGISTRY = JSON.parse(File.read(File.join(ROOT, "site/public/data/regions.json")))
end
require_relative "../scripts/battle_polish/Regions"
%w[KalosOpeningStory KalosPostViola KalosCamphrier KalosRouteSeven KalosConnecting].each do |path|
  require_relative "../scripts/regions/#{path}"
end
Pokemon = Struct.new(:species,:level,:item,:shiny,:super_shiny,:ability_index,:moves) do
  def egg?; false; end
  def fainted?; false; end
  def forget_all_moves; self.moves = []; end
  def learn_move(move); moves << move; end
end
Player = Struct.new(:party, :heal_calls) do
  def heal_party; self.heal_calls = heal_calls.to_i + 1; end
  def party_full?; party.length >= 6; end
end
Command=Struct.new(:code,:parameters)
Event=Struct.new(:id,:name,:map_id,:x,:y,:list)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:x,:y,:event) do
  def pbFacingEvent(_); event; end
end
def face_sycamore(alias_id=nil)
  canonical,id,name,x,y=BlueKalosPostViola::SYCAMORE_CONTACT
  mid=alias_id || canonical
  list=[Command.new(355,["BlueKalosPostViola.sycamore"]),Command.new(0,[])]
  event=Event.new(id,name,mid,x,y,list)
  $game_map=Map.new(mid,{id=>event})
  $game_player=Actor.new(7,15,event)
  event
end
module GameData
  class Species
    def self.try_get(id); Struct.new(:name).new(id.to_s); end
  end
  class Item
    def self.try_get(id); id == :SITRUSBERRY ? id : nil; end
  end
  class Move
    def self.try_get(id); id; end
  end
end
module TrainerBattle
  def self.start(*args)
    $trainers << args
    hook,$battle_hook=$battle_hook,nil
    hook.call if hook
    $win
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; $skip; end
end
module WildBattle
  def self.start_core(mon)
    $encounters << mon
    $game_temp.battle_rules.clear
    hook,$wild_hook=$wild_hook,nil
    hook.call if hook
    $outcome
  end
end
def setBattleRule(*rules); $game_temp.battle_rules[:fixture] = rules; end
def face_keeper(override=nil)
  mid,id,name,x,y=BlueKalosCamphrier::KEEPER_CONTACT
  mid=override || mid
  list=[Command.new(355,["BlueKalosCamphrier.keeper"]),Command.new(0,[])]
  event=Event.new(id,name,mid,x,y,list)
  $game_map=Map.new(mid,{id=>event})
  $game_player=Actor.new(7,15,event)
  event
end
def face_parfum(role, map_id=BlueKalosCamphrier::PARFUM_MAP)
  id,name,x,y,callback=BlueKalosCamphrier::PARFUM_CONTACTS.fetch(role)
  list=[Command.new(355,["BlueKalosCamphrier.#{callback}"]),Command.new(0,[])]
  event=Event.new(id,name,map_id,x,y,list)
  $game_map=Map.new(map_id,{id=>event})
  $game_player=Actor.new(x,y+1,event)
  event
end
def face_bridge(map_id=nil)
  canonical,id,name,x,y=BlueKalosRouteSeven::KEEPER_CONTACT
  mid=map_id || canonical
  list=[Command.new(355,["BlueKalosRouteSeven.play_flute"]),Command.new(0,[])]
  event=Event.new(id,name,mid,x,y,list)
  $game_map=Map.new(mid,{id=>event})
  $game_player=Actor.new(x,y+1,event)
  event
end
def face_scientist(map_id=nil)
  canonical,id,name,x,y=BlueKalosConnecting::SCIENTIST_CONTACT
  mid=map_id || canonical
  list=[Command.new(355,["BlueKalosConnecting.scientist"]),Command.new(0,[])]
  event=Event.new(id,name,mid,x,y,list)
  $game_map=Map.new(mid,{id=>event})
  $game_player=Actor.new(x,y+1,event)
  event
end
def _INTL(text,*); text; end
def pbMessage(text, options=nil, *)
  hook, $message_hook = $message_hook, nil
  hook.call(text) if hook
  options ? $pick : nil
end
def pbConfirmMessage(*)
  hook, $confirm_hook = $confirm_hook, nil
  hook.call if hook
  $confirm
end
def pbAddPokemonSilent(id, level)
  $adds << [id,level]
  $player.party << Pokemon.new(id,level) unless $no_delivery
  true
end
def check(ok,label); raise label unless ok; end
def setup
  $PokemonGlobal = PokemonGlobalMetadata.new
  $PokemonGlobal.blue_regions = BlueRegions.new_state("KALOS")
  $player=Player.new([Pokemon.new(:CHESPIN,10)])
  $game_map=Object.new
  $game_player=Struct.new(:x,:y).new(7,15)
  $game_temp=Struct.new(:battle_rules).new({})
  $trainers=[]; $adds=[]; $encounters=[]; $confirm=true; $win=false; $skip=false
  $message_hook=nil; $confirm_hook=nil; $battle_hook=nil; $wild_hook=nil; $no_delivery=false; $pick=0
  $PokemonGlobal.blue_regions
end
cam = BlueKalosCamphrier
post = BlueKalosPostViola
route = BlueKalosRouteSeven
producer=File.read(File.join(ROOT,"scripts/regions/kalos_post_viola.py"))
zone=producer.split("NPCS = {",2).last.split("ROSTER",2).first.split('"LAB_SYCAMORE":',2).last
id,event,name,x,y=post::SYCAMORE_CONTACT
pin=JSON.parse(File.read(File.join(ROOT,"qa/kalos_campaign/k04_sycamore_mapid_slice.json")))
check(pin["map_ids"]["LAB_SYCAMORE"]==id &&
      zone.scan("(#{event}, (#{x}, #{y}), \"#{name}\", \"sycamore\")").length==1,
      "authored professor event or MapID role changed")
castle_source=File.read(File.join(ROOT,"scripts/regions/kalos_camphrier.py"))
castle=castle_source.split("NPCS = {",2).last.split('"SHABBONEAU":',2).last.split(/^    "[A-Z0-9_]+":/,2).first
mid,num,name,x,y=cam::KEEPER_CONTACT
castle_pin=JSON.parse(File.read(File.join(ROOT,"qa/kalos_campaign/k04_camphrier_mapid_slice.json")))
check(castle_pin["map_ids"]["SHABBONEAU"]==mid &&
      castle.scan("(#{num}, (#{x}, #{y}), \"#{name}\", \"keeper\")").length==1,
      "castle source or MapID role changed")
garden=castle_source.split("NPCS = {",2).last.split('"PARFUM_JARDIM": (',2).last.split("\n}",2).first
check(castle_pin["map_ids"]["PARFUM_JARDIM"]==cam::PARFUM_MAP &&
      cam::PARFUM_CONTACTS.size==5 && cam::PARFUM_CONTACTS.values.map(&:first).sort==[401,402,403,404,405],
      "Parfum garden or event inventory drift")
cam::PARFUM_CONTACTS.each_value do |id,name,x,y,callback|
  check(garden.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"#{callback}\")").length==1,
        "Parfum role changed in the event generator: #{name}")
end
bridge_source=File.read(File.join(ROOT,"scripts/regions/kalos_route_seven.py"))
bridge_mid,bridge_event,bridge_name,bridge_x,bridge_y=route::KEEPER_CONTACT
check(castle_pin["map_ids"]["R07_LESTE"]==bridge_mid &&
      bridge_source.scan("\"R07_LESTE\": ((#{bridge_event}, (#{bridge_x}, #{bridge_y}), \"#{bridge_name}\", \"play_flute\")").length==1,
      "the authored Route 7 bridge event changed")
cave=BlueKalosConnecting
cave_source=File.read(File.join(ROOT,"scripts/regions/kalos_connecting.py"))
cave_mid,cave_event,cave_name,cave_x,cave_y=cave::SCIENTIST_CONTACT
check(castle_pin["map_ids"]["CAVERNA_CONEXAO"]==cave_mid &&
      cave_source.scan("\"CAVERNA_CONEXAO\": ((#{cave_event}, (#{cave_x}, #{cave_y}), \"#{cave_name}\", \"scientist\")").length==1,
      "the authored southern cave scientist changed")
Dir.mktmpdir("kalos-k04-source") do |fixture|
  Dir.chdir(fixture) do
    s=setup
    f=BlueKalosOpening.flags
    FileUtils.mkdir_p("Data")
    File.write(post::READY_FILE,post::READY_VALUE)
    face_sycamore
    check(!post.sycamore && !cam.r05_open? && $trainers.empty?, "bypassed BUG")
    check(BlueRegions.award(s,"KALOS","BUG"),"fixture could not grant scoped prior BUG")
    face_sycamore(5109)
    check(!post.sycamore && $trainers.empty? && !f.key?("sycamore_won"),"R04 copied laboratory role")
    wrong=face_sycamore
    wrong.list[0].parameters=["BlueKalosPostViola.dexio"]
    check(!post.sycamore && $trainers.empty?,"wrong active page started lab battle")
    face_sycamore
    $message_hook=->(_) { $game_player=$game_player.dup }
    check(!post.sycamore && $trainers.empty? && !f.key?("sycamore_won"),"stale intro spent battle")
    face_sycamore
    $win=true
    $battle_hook=-> { $game_map=$game_map.dup }
    check(!post.sycamore && !cam.r05_open? && !f.key?("sycamore_won") &&
          $trainers.length==1,"stale win opened R05")
    $trainers.clear
    $win=false
    face_sycamore(905)
    check(!post.sycamore && !cam.r05_open? && !f.key?("sycamore_won"),"loss opened R05")
    $win=true
    $player.party.concat(Array.new(5){Pokemon.new(:PIDGEY,5)})
    check(!post.sycamore && f["sycamore_won"]==true &&
          !cam.r05_open? && $adds.empty?, "full party lost battle receipt or opened R05")
    check($trainers==Array.new(2,[:BLUE_KALOS_SYCAMORE,"Sycamore",0]),"wrong trainer")
    $player.party.pop
    $pick=3
    check(!post.sycamore && !cam.r05_open? && $trainers.length==2,"canceled partner passed or rematched")
    $pick=1
    $confirm_hook=-> { $game_player=$game_player.dup }
    check(!post.sycamore && f["sycamore_won"] && !cam.r05_open? && $adds.empty?,
          "stale confirmation gave partner or opened R05")
    face_sycamore
    $no_delivery=true
    check(!post.sycamore && !cam.r05_open? && !f.key?("sycamore_partner"),
          "native success without received Pokémon opened R05")
    $no_delivery=false
    $adds.clear
    $message_hook=->(_) { check(!post.sycamore,"reentered partner choice") }
    check(post.sycamore && !post.sycamore && cam.r05_open? && $adds==[[:CHARMANDER,10]],
          "partner is not exact/once")
    check(!cam.r06_open? && !cam.butler && !route.bridge_open?, "missing castle sequence")
    check(!cam.keeper && !cam.r06_open?,"wrong event or no Shabboneau contact")
    city=face_keeper(5022)
    city.name="KALOS_CASTLE_GUIDE"
    city.x,city.y=15,12
    city.list[0].parameters=["BlueKalosCamphrier.find_castle"]
    guide=false
    $message_hook=->(line) { guide=line.include?("Castelo Shabboneau") }
    cam.find_castle # Informational callback returns the dialog result, not true.
    check(guide && !cam.keeper && !cam.r06_open?,"town guide #401 counted as castle keeper")
    face_keeper(5022)
    check(!cam.keeper && !cam.r06_open?,"copied castle event granted R06 on a different map")
    wrong=face_keeper
    wrong.list[0].parameters=["BlueKalosCamphrier.find_castle"]
    check(!cam.keeper && !cam.r06_open?,"wrong active page granted R06")
    event=face_keeper
    $game_player.event=event.dup
    check(!cam.keeper && !cam.r06_open?,"copied event object granted R06")
    face_keeper
    $message_hook=->(_) { $game_player=$game_player.dup }
    check(!cam.keeper && !cam.r06_open? && !f.key?("shabboneau_briefed"),
          "stale briefing opened R06")
    face_keeper
    $message_hook=->(_) { check(!cam.keeper, "keeper briefing reentered") }
    check(cam.keeper && cam.r06_open? && !cam.tracks(:east) && !cam.butler,"wrong labyrinth state")
    before=f.dup
    face_keeper(913)
    check(cam.keeper && f==before && !f.key?("palace_flute_loan"),
          "exact legacy contact replay changed receipt or issued flute")
    face_parfum(:butler)
    check(!cam.butler && !f.key?("palace_flute_loan"),"butler lent flute before Furfrou")
    valid=face_parfum(:shauna_west)
    $game_player.event=valid.dup
    check(!cam.shauna(:west) && !f.key?("furfrou_post"),"copy replaced real Shauna")
    face_parfum(:shauna_west,5111)
    check(!cam.shauna(:west) && !f.key?("furfrou_post"),"Route 6 copy treated as Parfum")
    face_parfum(:shauna_east)
    check(!cam.shauna(:west) && !f.key?("furfrou_post"),"the wrong Shauna post counted")
    face_parfum(:shauna_west)
    $confirm_hook=-> { $game_map=$game_map.dup }
    check(!cam.shauna(:west) && !f.key?("furfrou_post"),"stale map dialog wrote progress")
    face_parfum(:shauna_west)
    $confirm_hook=-> { s["current"]="HOENN" }
    check(!cam.shauna(:west) && !f.key?("furfrou_post"),"stale region dialog wrote progress")
    s["current"]="KALOS"
    face_parfum(:shauna_west)
    $confirm_hook=-> { $game_player.y+=1 }
    check(!cam.shauna(:west) && !f.key?("furfrou_post"),"stale position wrote progress")
    changing=face_parfum(:shauna_west)
    $confirm_hook=-> { changing.list[0].parameters=["BlueKalosCamphrier.shauna(:east)"] }
    check(!cam.shauna(:west) && !f.key?("furfrou_post"),"stale active page wrote progress")
    face_parfum(:shauna_west,916)
    $confirm_hook=-> { check(!cam.shauna(:west),"Shauna dialogue reentered") }
    check(cam.shauna(:west) && f["furfrou_stage"]=="middle","legacy west post did not remain valid")
    face_parfum(:tracks_west)
    check(!cam.tracks(:west) && !cam.tracks(:east),"wrong first direction or callback advanced")
    face_parfum(:tracks_east,5022)
    check(!cam.tracks(:east) && f["furfrou_stage"]=="middle","town tracks advanced")
    face_parfum(:tracks_east)
    check(cam.tracks(:east) && f["furfrou_stage"]=="north" && !f.key?("furfrou_post"),
          "wrong first labyrinth progression")
    face_parfum(:shauna_east)
    check(cam.shauna(:east),"second post did not confirm")
    face_parfum(:tracks_east)
    check(!cam.tracks(:east) && !f.key?("furfrou_found"),"wrong second tracks marked found")
    face_parfum(:tracks_west)
    check(cam.tracks(:west) && f["furfrou_found"]==true && !cam.tracks(:west),
          "right second tracks not committed exactly once")
    face_parfum(:butler,5139)
    check(!cam.butler && !f.key?("palace_flute_loan"),"castle butler copy issued the flute")
    invalid=face_parfum(:butler)
    invalid.list[0].parameters=["BlueKalosCamphrier.keeper"]
    check(!cam.butler && !f.key?("palace_flute_loan"),"wrong active page lent the flute")
    face_parfum(:butler)
    seen=false
    $message_hook=-> (_) { seen=(f["palace_flute_loan"]==true); check(!cam.butler,"loan reentered") }
    check(cam.butler && seen && !cam.butler && !route.bridge_open?,
          "loan was not idempotent or opened without a result")
    face_bridge
    check(!route.play_flute && $encounters.empty?, "battle fired without marker")
    File.write(route::READY_FILE,route::READY_VALUE)
    face_bridge(5106)
    check(!route.play_flute && $encounters.empty?,"garden copy started the native fight")
    authored=face_bridge
    $game_player.event=authored.dup
    check(!route.play_flute && $encounters.empty?,"copied keeper started the native fight")
    inactive=face_bridge
    inactive.list[0].parameters=["BlueKalosRouteSeven.bridge_sign"]
    check(!route.play_flute && $encounters.empty?,"wrong page started native fight")
    face_bridge
    $confirm_hook=-> { $game_player.y+=1 }
    check(!route.play_flute && $encounters.empty?,"stale player position entered the battle")
    face_bridge
    $message_hook=->(_) { $game_map=$game_map.dup }
    check(!route.play_flute && $encounters.empty?,"stale awakening entered native fight")
    face_bridge(914)
    $skip=true
    check(!route.play_flute && $encounters.empty?, "skipped engine counted as a battle")
    $skip=false; $confirm=false
    check(!route.play_flute && $encounters.empty?, "decline still started encounter")
    $confirm=true
    [0,2,3,true,nil].each do |outcome|
      $outcome=outcome
      check(!route.play_flute && !route.bridge_open? && !f.key?("r07_snorlax_result"),
            "unverified outcome opened the bridge: #{outcome.inspect}")
    end
    f["r07_snorlax_result"]="invalid"
    check(!route.play_flute && !route.bridge_open? && $encounters.length==5,"invalid receipt retried")
    f.delete("r07_snorlax_result")
    $outcome=1
    $wild_hook=-> { $player=$player.dup }
    check(!route.play_flute && !route.bridge_open? && !f.key?("r07_snorlax_result") &&
          $encounters.length==6,"native KO with a stale player opened the bridge")
    $encounters.pop
    face_bridge
    check(route.play_flute && route.bridge_open? && !route.play_flute &&
          f["r07_snorlax_result"]=="defeated" && $encounters.length==6,"KO or retry changed")
    check($encounters.all? { |pkmn| pkmn.species==:SNORLAX && pkmn.level==15 &&
          pkmn.item==:SITRUSBERRY && pkmn.moves==route::MOVES },"constructed encounter changed")
    # Separate synthetic state, with real award prerequisites, for the capture result.
    s=setup; f=BlueKalosOpening.flags
    check(BlueRegions.award(s,"KALOS","BUG"),"cannot seed BUG")
    f.update("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR",
             "shabboneau_briefed"=>true,"furfrou_found"=>true)
    face_parfum(:butler)
    check(cam.butler && !route.bridge_open?,"capture fixture loan opened bridge")
    $outcome=4
    face_bridge
    $wild_hook=-> { $game_player.event=$game_player.event.dup }
    check(!route.play_flute && !route.bridge_open? && !f.key?("r07_snorlax_result") &&
          $encounters.length==1,"native capture with a replaced contact opened the bridge")
    $encounters.clear
    face_bridge
    check(route.play_flute && route.bridge_open? && !route.play_flute &&
          f["r07_snorlax_result"]=="caught" && $encounters.length==1,"capture result not once")
    f.delete("r07_snorlax_result")
    face_scientist
    check(!cave.scientist && !$player.heal_calls,"scientist skipped the bridge gate")
    f["r07_snorlax_result"]="caught"
    checkpoint=Marshal.dump(s)
    face_scientist(5112)
    check(!cave.scientist && !$player.heal_calls,"copied scientist in R07 healed party")
    event=face_scientist
    event.list[0].parameters=["BlueKalosConnecting.cliff_sign"]
    check(!cave.scientist && !$player.heal_calls,"wrong page healed party")
    face_scientist
    $confirm=false
    check(!cave.scientist && !$player.heal_calls,"refused treatment healed party")
    $confirm=true
    face_scientist
    $confirm_hook=-> { $game_map=$game_map.dup }
    check(!cave.scientist && !$player.heal_calls,"stale map healed party")
    change=face_scientist
    $confirm_hook=-> { $game_player.event=change.dup }
    check(!cave.scientist && !$player.heal_calls,"stale event healed party")
    face_scientist
    $confirm_hook=-> { $player.party[0]=$player.party[0].dup }
    check(!cave.scientist && !$player.heal_calls,"stale party member healed party")
    face_scientist
    $confirm_hook=-> { $player=$player.dup }
    check(!cave.scientist && !$player.heal_calls,"stale player healed party")
    face_scientist(917)
    $confirm_hook=-> { check(!cave.scientist,"scientist confirmation reentered") }
    check(cave.scientist && $player.heal_calls==1 && Marshal.dump(s)==checkpoint,
          "exact accepted scientist did not heal once or changed the checkpoint/state")
    s["current"]="HOENN"
    check(!route.bridge_open?,"gate remained open outside Kalos")
  end
end
puts "KALOS_K04_SOURCE_PROGRESSION_OK sycamore=real_contact_loss_win_defer_pick_once stale_context_denied=true positive_custody_required=true castle=exact_keeper_and_stale_denied r06=authored_briefing_only parfum=exact_five_contacts_two_steps_stale_denied flute=exact_butler_once bridge=exact_keeper_escape_closed_stale_denied_ko_or_capture_once scientist=exact_contact_reentry_stale_party_denied"
