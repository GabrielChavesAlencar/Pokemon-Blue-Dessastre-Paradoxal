# Code-only Shalour contracts. UI, battle outcomes, positions and inventory are fixtures.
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
module BlueKalosReflection
  def self.flags; BlueKalosOpening.flags; end
end
require_relative "../scripts/regions/KalosShalourTower"
require_relative "../scripts/regions/KalosShalourGym"
module BattleCreationHelperMethods
  def self.skip_battle?; $skip; end
end
module TrainerBattle
  def self.start_core(*args)
    $battles << args
    hook, $battle_hook = $battle_hook, nil
    hook.call if hook
    $game_temp.battle_rules.clear
    $outcome
  end
end
module GameData
  class Item
    def self.try_get(id); Struct.new(:move).new($tm_move) if id==:TM98; end
  end
end
class Mon
  def egg?; false; end
  def fainted?; false; end
end
Player=Struct.new(:party,:badges,:gender) do
  def female?; gender==:female; end
end
Actor=Struct.new(:event,:x,:y) do
  def pbFacingEvent(_); event; end
end
Bag=Struct.new(:items) do
  def quantity(id); items.fetch(id,0); end
end
Command=Struct.new(:code,:parameters)
Event=Struct.new(:id,:name,:map_id,:x,:y,:list)
WorldMap=Struct.new(:map_id,:events)
def _INTL(text,*); text; end
def pbMessage(*)
  hook, $message_hook = $message_hook, nil
  hook.call if hook
  nil
end
def setBattleRule(*args); $game_temp.battle_rules[:scenario]=args; end
def pbReceiveItem(id)
  $attempts << id
  return false unless $accept
  $bag.items[id]=$bag.quantity(id)+1 unless $pretend
  hook,$reward_hook=$reward_hook,nil
  hook.call if hook
  true
end
def check(ok,label); raise label unless ok; end
def setup
  $PokemonGlobal=PokemonGlobalMetadata.new
  $PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
  $battles=[]; $attempts=[]; $outcome=1; $skip=false
  $accept=true; $pretend=false; $reward_hook=nil; $tm_move=:POWERUPPUNCH
  $player=Player.new([Mon.new],Array.new(8,true),:female)
  $game_temp=Struct.new(:battle_rules).new({})
  $bag=Bag.new({})
  $message_hook=nil; $battle_hook=nil
  face_tower
  $PokemonGlobal.blue_regions
end

def face_tower(mid=5152)
  _,id,name,x,y=BlueKalosShalourTower::RIVAL_CONTACT
  event=Event.new(id,name,mid,x,y,[Command.new(355,["BlueKalosShalourTower.rival"]),Command.new(0,[])])
  $game_map=WorldMap.new(mid,{id=>event})
  $game_player=Actor.new(event,x,y+1)
end

def face_gym
  id,name,x,y=BlueKalosShalourGym::KORRINA_EVENT
  # Synthetic MapID, not an allocation. The authored event fields stay exact.
  event=Event.new(id,name,5904,x,y)
  $game_map=Struct.new(:map_id,:events).new(5904,{id=>event})
  $game_player=Actor.new(event,x,y+1)
end
tower=BlueKalosShalourTower
gym=BlueKalosShalourGym
id,name,x,y=gym::KORRINA_EVENT
source=File.read(File.join(ROOT,"scripts/regions/kalos_shalour_gym.py"))
check(source.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"korrina\")").length==1,
      "physical callback no longer matches authored gym")
hall=JSON.parse(File.read(File.join(ROOT,"qa/kalos_campaign/k06_tower_mapid_slice.json")))
rival_producer=File.read(File.join(ROOT,"scripts/regions/kalos_shalour_tower.py"))
mid,contact_id,contact_name,contact_x,contact_y=tower::RIVAL_CONTACT
check(hall.fetch("map")["symbol"]=="TORRE_MESTRA_TERREO" && hall.fetch("map")["id"]==mid &&
      rival_producer.include?("(#{contact_id}, (#{contact_x}, #{contact_y}), \"#{contact_name}\", \"rival\")"),
      "authored tower rival event does not match the registered hall")
Dir.mktmpdir("kalos-k06-shalour-source") do |fixture|
  Dir.chdir(fixture) do
    FileUtils.mkdir_p("Data")
    s=setup; local=BlueKalosOpening.flags
    tower.guru; tower.korrina
    check(!tower.rival && !gym.gym_open? && !gym.korrina && !gym.claim_tm(local) && $battles.empty?,
          "talking or uncompiled source opened gym")
    File.write(tower::READY_FILE,tower::READY_VALUE)
    File.write(gym::READY_FILE,gym::READY_VALUE)
    [["CHESPIN",0],["FENNEKIN",1],["FROAKIE",2],[nil,tower::VISITOR_PARTY]].each do |starter,version|
      [:female,:male].each do |gender|
        s=setup; local=BlueKalosOpening.flags; original=$player.party.first
        s["initial"]="HOENN" if starter.nil?
        $player.gender=gender
        local["starter"]=starter if starter
        expected=[gender==:female ? :BLUE_KALOS_TOWER_RIVAL_M : :BLUE_KALOS_TOWER_RIVAL_F,
                  gender==:female ? "Calem" : "Serena",version]
        check(tower.rival && !tower.rival && $battles==[expected] && gym.gym_open? &&
              !gym.arena_open? && $player.party.first.equal?(original),"wrong rival/starter or affected party")
      end
    end
    s=setup; local=BlueKalosOpening.flags
    [
      -> { face_tower(5141) },
      -> { $game_player.event=$game_player.event.dup },
      -> { $game_player.event.list[0].parameters=["BlueKalosShalourTower.upper_sign"] },
    ].each do |wrong|
      face_tower
      wrong.call
      check(!tower.rival && !gym.gym_open? && $battles.empty?,"remote or copied contact started rival")
    end
    face_tower
    $message_hook=-> { $game_player.x+=1 }
    check(!tower.rival && $battles.empty? && !gym.gym_open?,"stale rival dialog started battle")
    face_tower
    $battle_hook=-> { $game_map=$game_map.dup }
    check(!tower.rival && $battles.size==1 && !gym.gym_open?,"stale rival victory opened gym")
    face_tower
    $battle_hook=-> { $game_temp.battle_rules[:foreign]=:keep; raise "fixture battle failure" }
    begin
      tower.rival
      raise "missing fixture battle failure"
    rescue RuntimeError => error
      raise unless error.message=="fixture battle failure"
    end
    check($game_temp.battle_rules=={foreign: :keep} && !gym.gym_open?,
          "failed rival battle cleared another rule or opened the gym")
    $game_temp.battle_rules.clear
    $battles.clear
    face_tower(917)
    $outcome=2
    check(!tower.rival && !gym.gym_open?,"rival defeat unlocked gym")
    $outcome=1
    $message_hook=-> { check(!tower.rival,"tower opened twice during dialogue") }
    check(tower.rival && gym.gym_open? && !gym.arena_open? && !gym.korrina && !gym.claim_tm(local),
          "rival win unlocked too much")
    face_gym
    gym::TRAINERS.each_with_index do |(key,(kind,trainer,_)),i|
      check(!gym.arena_open? && !gym.korrina,"fewer than four skaters opened arena")
      check(gym.trainer(key) && !gym.trainer(key) && gym.wins(local)==i+1 &&
            $battles.last==[kind,trainer,0],"wrong skater or repeated point")
    end
    check(gym.arena_open? && !gym.claim_tm(local) && $attempts.empty?, "free TM before leader")
    $outcome=2
    check(!gym.korrina && !local.key?("shalour_korrina_won"), "lost match awarded badge")
    $outcome=1; $tm_move=:WRONG
    before=$player.badges.dup
    check(gym.korrina && s["achievements"]=={"KALOS"=>["RUMBLE"]} && $player.badges==before &&
          !local.key?("shalour_tm98_received") && $attempts.empty?, "badge scope or wrong TM")
    $tm_move=:POWERUPPUNCH
    event=$game_player.event
    $game_player.event=event.dup
    check(!gym.korrina && !gym.claim_tm(local) && $attempts.empty?, "copy of leader event granted TM")
    $game_player.event=event
    event.x+=1
    check(!gym.claim_tm(local) && $attempts.empty?, "wrong tile granted TM")
    event.x=x
    $accept=false
    check(!gym.korrina && !local.key?("shalour_tm98_received"),"full bag set receipt")
    $accept=true; $pretend=true
    check(!gym.korrina && !local.key?("shalour_tm98_received"),"success without bag delta set receipt")
    $pretend=false
    $reward_hook=-> { check(!gym.claim_tm(local),"nested confirmation granted extra TM") }
    check(gym.korrina && !gym.korrina && !gym.claim_tm(local) && $bag.quantity(:TM98)==1 &&
          $attempts.length==3 && $battles.count([:BLUE_KALOS_SHALOUR_LEADER,"Korrina",0])==2,
          "authentic TM retry duplicated-battle or reward")
  end
end
puts "KALOS_K06_SOURCE_SHALOUR_GYM_OK tower_rival=8_variants contact=5152:1602 stale_win_denied=1 skaters=4 rumble=kalos_only tm98=1501:9,4_once"
