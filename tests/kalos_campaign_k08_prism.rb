# Code-only: stock-facing contact, UI and battle result are modeled; no engine or saves.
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
module BlueKalosPowerGenerator
  def self.flags; BlueKalosOpening.flags; end
  def self.power_online?; $grid; end # The actual power rule was proved separately.
end
require_relative "../scripts/regions/KalosPrismTower"
require_relative "../scripts/regions/KalosLaverreTrail"
class Mon
  def egg?; false; end
  def fainted?; false; end
end
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y,:list)
Command=Struct.new(:code,:parameters)
module TrainerBattle
  def self.start_core(*args)
    $fights << args
    hook,$on_battle=$on_battle,nil
    hook.call if hook
    $game_temp.battle_rules.clear
    $outcome
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module GameData
  class Item
    def self.try_get(id); Struct.new(:move).new($move) if id==:TM24; end
  end
end
def _INTL(text,*); text; end
def pbMessage(text, choices=nil, *)
  unless choices
    $on_line.call(text) if $on_line
    return nil
  end
  hook,$on_menu=$on_menu,nil; hook.call if hook
  $answer
end
def setBattleRule(*rule); $game_temp.battle_rules[:fixture]=rule; end
def pbReceiveItem(id)
  return false unless $accept
  $received << id
  true
end
def check(ok,label); raise label unless ok; end
tower=BlueKalosPrismTower
trail=BlueKalosLaverreTrail
data=File.read(File.join(ROOT,"scripts/regions/kalos_prism_tower.py"))
tower::QUIZ_EVENTS.each_with_index do |(id,name,x,y),idx|
  check(data.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"quiz(#{idx})\")").length==1,
        "quiz station binding differs")
  kind,names=tower::OPPONENTS[idx]
  names.each { |name| check(data.include?("(\"#{kind}\", \"#{name}\","),"quiz opponent absent in PBS") }
end
id,name,x,y=tower::CLEMONT_EVENT
check(data.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"clemont\")").length==1,
      "Clemont authored contact differs")
answers=["Pikachu","Fletchling","Panpour","Vivillon"]
answers.each_with_index do |answer,i|
  check(tower.question(i)[1][tower::CORRECT[i]]==answer,"author's current answer text changed")
end
Dir.mktmpdir("kalos-k08-prism-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    local=BlueKalosOpening.flags
    $player=Struct.new(:party,:badges).new([Mon.new],Array.new(8,true))
    prior=$player.badges.dup
    fixtures=tower::QUIZ_EVENTS.to_h { |id,n,x,y| [id,Event.new(id,n,5907,x,y)] }
    $game_map=Struct.new(:map_id,:events).new(5907,fixtures)
    $game_player=Actor.new(fixtures.fetch(2901))
    $game_temp=Struct.new(:battle_rules).new({})
    $fights=[]; $on_menu=nil; $on_battle=nil; $outcome=1
    $received=[]; $accept=true; $move=:THUNDERBOLT; $grid=false
    FileUtils.mkdir_p("Data")
    File.write(tower::READY_FILE,tower::READY_VALUE)
    File.write(trail::READY_FILE,trail::READY_VALUE)
    check(!tower.entry_open? && !tower.quiz(0) && !tower.arena_open? && !tower.clemont &&
          $fights.empty?,"power-off did not close gates")
    $grid=true
    tower::QUIZ_EVENTS.each_with_index do |(id,_,x,y),i|
      kind,names=tower::OPPONENTS.fetch(i)
      event=fixtures.fetch(id)
      $game_player.event=event
      before=$fights.length
      check(!tower.arena_open? && !tower.clemont,"fewer than four stations reached Clemont")
      if i+1<tower::QUIZ_EVENTS.length
        $game_player.event=fixtures.fetch(tower::QUIZ_EVENTS[i+1][0])
        check(!tower.quiz(i+1) && $fights.length==before,"out-of-order station launched")
        $game_player.event=event
      end
      $answer=3
      check(!tower.quiz(i) && $fights.length==before,"cancel started battle")
      $answer=tower::CORRECT[i]
      $game_player.event=event.dup
      check(!tower.quiz(i) && $fights.length==before,"forged duplicate event accepted")
      $game_player.event=event
      event.x=x+1
      check(!tower.quiz(i) && $fights.length==before,"wrong tile accepted")
      event.x=x
      $on_menu=-> { $game_player.event=nil }
      check(!tower.quiz(i) && $fights.length==before,"stale faced event after UI accepted")
      $game_player.event=event
      if i>0
        previous=tower.key(i-1)
        $on_menu=-> { local.delete(previous) }
        check(!tower.quiz(i) && $fights.length==before,"stale predecessor accepted")
        local[previous]=true
      end
      [0,1,2].reject { |n| n==tower::CORRECT[i] }.each do |wrong|
        $answer=wrong
        started=$fights.length
        check(!tower.quiz(i) && !local.key?(tower.key(i)) &&
              $fights.last==[kind,names[wrong],0] &&
              !tower.quiz(i) && $fights.length==started+1, "wrong victory advanced or repeated")
      end
      $answer=tower::CORRECT[i]; $outcome=2
      check(!tower.quiz(i) && !local.key?(tower.key(i)), "loss after correct answer advanced")
      $outcome=1
      if i==2
        $on_battle=-> { $game_player.event=nil }
        check(!tower.quiz(i) && !local.key?(tower.key(i)), "stale contact after battle advanced")
        $game_player.event=event
      end
      $on_menu=-> { check(!tower.quiz(i),"nested station interaction started") }
      check(tower.quiz(i) && !tower.quiz(i) && local[tower.key(i)]==true &&
            $fights.last==[kind,names[$answer],0],"correct win missing or duplicated")
    end
    check(tower.arena_open? && !tower.voltage_open? && !trail.route_open?,
          "four stations opened Route 14 without a real leader result")
    kind=[:BLUE_KALOS_PRISM_LEADER,"Clemont",0]
    check(!tower.clemont && !$fights.include?(kind),"quiz tile reached leader after four wins")

    # 5153 is the canonical reserved Arena, not a new install/reservation.
    id,name,x,y=tower::CLEMONT_EVENT
    mapid=5153
    page=[Command.new(355,["BlueKalosPrismTower.clemont"]),Command.new(0,[])]
    arena=Event.new(id,name,mapid,x,y,page)
    arena_map=Struct.new(:map_id,:events).new(mapid,{id=>arena})
    $game_map=arena_map
    $game_player.event=arena.dup
    check(!tower.clemont && !$fights.include?(kind),"copied object reached Clemont")
    $game_player.event=arena
    arena.x=x+1
    check(!tower.clemont && !$fights.include?(kind),"wrong arena tile launched battle")
    arena.x=x
    arena.map_id=arena_map.map_id=5155
    check(!tower.clemont && !$fights.include?(kind),"exact cloned arena contact worked in foreign quiz MapID")
    arena.map_id=arena_map.map_id=mapid
    arena.list=[Command.new(355,["BlueKalosPowerGenerator.restore_grid"]),Command.new(0,[])]
    check(!tower.clemont && !$fights.include?(kind),"Usina event page admitted leader")
    arena.list=page
    $on_line=->(line) { $game_player.event=nil if line.include?("estratégia") }
    check(!tower.clemont && !$fights.include?(kind),"stale contact after intro launched battle")
    $game_player.event=arena
    $on_line=->(line) do
      if line.include?("estratégia")
        $game_player.event=arena_map.events[id]=arena.dup
      end
    end
    check(!tower.clemont && !$fights.include?(kind),"same-shape event replacement launched battle")
    $game_player.event=arena_map.events[id]=arena
    $on_line=nil
    $outcome=2
    check(!tower.clemont && !tower.voltage_open? && $fights.count(kind)==1,"leader defeat gave Voltage")

    $outcome=1
    $on_battle=-> { $game_player.event=nil }
    check(!tower.clemont && !tower.voltage_open? && $fights.count(kind)==2,"won after losing contact set badge")
    $game_player.event=arena
    $on_line=->(line) do
      if line.include?("estratégia")
        check(!tower.clemont,"nested battle call accepted")
      elsif line.include?("conquistou")
        $game_player.event=nil
      end
    end
    check(tower.clemont && tower.voltage_open? && $received.empty? &&
          state["achievements"]=={"KALOS"=>["VOLTAGE"]} && $player.badges==prior,
          "Clemont win was not local or notified prize outside the arena")
    $on_line=nil
    check(!tower.clemont && $received.empty?,"remote TM retry accepted after an actual win")
    $game_player.event=arena
    $move=:WRONG
    check(!tower.clemont && $received.empty?,"wrong item move was accepted")
    $move=:THUNDERBOLT; $accept=false
    check(!tower.clemont && !local.key?("prism_tm24_received"),"full bag set Thunderbolt")
    $accept=true
    check(tower.clemont && !tower.clemont && $received==[:TM24] && $fights.count(kind)==3,
          "TM24 retry duplicated reward or leader rematch")
    check(trail.route_open?,"legitimate local Voltage did not open the authored Route 14 gate")
    regional_wins=state["achievements"]["KALOS"]
    state["achievements"]["KALOS"]=[]
    check(local["prism_clemont_won"]==true && !trail.route_open?,
          "leader marker alone bypassed the local badge")
    state["achievements"]["KALOS"]=regional_wins
    $grid=false
    check(tower.voltage_open? && !trail.route_open?,"loss of transmission did not close the eastern exit")
    $grid=true
    check(trail.route_open?,"restoring the same legitimate transmission/badge did not reopen the gate")
  end
end
puts "KALOS_K08_SOURCE_PRISM_OK blackout=closed stations=4 pbs=12 wrong_answers=no_clear stale_predecessor_or_contact=denied clemont_contact=authored stale_intro_or_battle=denied voltage=kalos_only tm24=contact_once r14=power_and_local_voltage"
