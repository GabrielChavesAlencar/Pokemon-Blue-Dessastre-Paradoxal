# Ruby source-only contract. Test doubles represent UI, combat return and movement.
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
# The authenticated prior fossil-stage receipt is modeled in memory, not rerun.
module BlueKalosGlittering
  def self.flags; BlueKalosOpening.flags; end
end
require_relative "../scripts/regions/KalosCyllage"
require_relative "../scripts/regions/KalosCyllageField"
Item=Struct.new(:id,:move,:hm) do
  def is_HM?; hm; end
end
module GameData
  class Item
    def self.try_get(id); $items[id]; end
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; $skip; end
end
module TrainerBattle
  def self.start_core(*args)
    $calls << args
    $game_temp.battle_rules.clear
    hook, $battle_hook = $battle_hook, nil
    hook.call if hook
    $outcome
  end
end
Mon=Struct.new(:moves,:fainted) do
  def egg?; false; end
  def fainted?; fainted; end
  def hasMove?(move); moves.include?(move); end
end
Actor=Struct.new(:x,:y,:direction,:facing) do
  def pbFacingEvent(_); facing; end
end
Command=Struct.new(:code,:parameters)
Event=Struct.new(:id,:name,:map_id,:x,:y,:list)
WorldMap=Struct.new(:map_id,:events)
Bag=Struct.new(:items) do
  def quantity(id); items.fetch(id,0); end
  def has?(id); quantity(id)>0; end
end
def setBattleRule(*rules); $game_temp.battle_rules[:fixture]=rules; end
def _INTL(text,*); text; end
def pbMessage(*)
  hook, $message_hook = $message_hook, nil
  hook.call if hook
  nil
end
def pbReceiveItem(id)
  $claims << id
  return false unless $accept
  $bag.items[id]=$bag.quantity(id)+1
  hook,$reward_hook=$reward_hook,nil
  hook.call if hook
  true
end
def check(ok,label); raise label unless ok; end
def setup
  $PokemonGlobal=PokemonGlobalMetadata.new
  $PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
  f=BlueKalosOpening.flags
  f.update("glittering_flare_entrance"=>true,"glittering_flare_lower"=>true,
           "glittering_flare_pair"=>true,"glittering_fossil"=>"JAWFOSSIL")
  $player=Struct.new(:party,:badges).new([Mon.new([],false)],Array.new(8,true))
  $bag=Bag.new({}); $skip=false; $outcome=0; $accept=true; $reward_hook=nil
  $game_temp=Struct.new(:battle_rules).new({})
  $items={HM04:Item.new(:HM04,:STRENGTH,true),TM39:Item.new(:TM39,:SOMETHING_ELSE,false),
          TM73:Item.new(:TM73,:SOMETHING_ELSE,false)}
  $calls=[]; $claims=[]; $message_hook=nil; $battle_hook=nil
  face_grant
  $PokemonGlobal.blue_regions
end
def face_grant(mid=5057)
  _,id,name,x,y=BlueKalosCyllage::GRANT_CONTACT
  event=Event.new(id,name,mid,x,y,[Command.new(355,["BlueKalosCyllage.grant"]),Command.new(0,[])])
  $game_map=WorldMap.new(mid,{id=>event})
  $game_player=Actor.new(x,y+1,8,event)
end
town=BlueKalosCyllage
field=BlueKalosCyllageField
producer=File.read(File.join(ROOT,"scripts/regions/kalos_cyllage_field.py"))
id,name,x,y=field::SIDE_REWARD_EVENT
binding="(#{id}, (#{x}, #{y}), \"#{name}\", \"side_reward\")"
check(producer.scan(binding).length==1,"authored side reward disagrees")
gym=JSON.parse(File.read(File.join(ROOT,"qa/kalos_campaign/k05_cyllage_mapid_slice.json")))
grant_producer=File.read(File.join(ROOT,"scripts/regions/kalos_cyllage.py"))
grant_mid,grant_id,grant_name,grant_x,grant_y=town::GRANT_CONTACT
check(gym.fetch("map")["symbol"]=="GINASIO_CYLLAGE" && gym.fetch("map")["id"]==grant_mid &&
      grant_producer.include?("(#{grant_id}, (#{grant_x}, #{grant_y}), \"#{grant_name}\", \"grant\")"),
      "the authored Grant gym event disagrees")
Dir.mktmpdir("kalos-k05-strength-source") do |fixture|
  Dir.chdir(fixture) do
    state=setup
    f=BlueKalosOpening.flags
    prior=$player.badges.dup
    state["achievements"]["HOENN"]=["STONE"]
    check(!field.route_open? && !town.grant && $calls.empty?, "no readiness unlocked Grant")
    FileUtils.mkdir_p("Data")
    File.write(town::READY_FILE,town::READY_VALUE)
    $skip=true
    check(!town.grant && $calls.empty?, "engine skip dispatched Grant")
    $skip=false
    $outcome=1
    face_grant(5045)
    check(!town.grant && $calls.empty?,"Grant was invoked outside his gym")
    face_grant
    $game_player.facing.list[0].parameters=["BlueKalosCyllage.center"]
    check(!town.grant && $calls.empty?,"another gym event called Grant")
    face_grant(917)
    $message_hook=-> { $game_player.x+=1 }
    check(!town.grant && $calls.empty?,"Grant started after the player moved during dialog")
    face_grant
    $battle_hook=-> { $game_map=$game_map.dup }
    check(!town.grant && $calls.size==1 && !f.key?("cyllage_grant_won") && !field.route_open?,
          "stale victory wrote CLIFF")
    $calls.clear
    face_grant
    $outcome=2
    check(!town.grant && !field.route_open? && !f.key?("cyllage_grant_won"), "loss granted CLIFF")
    $outcome=1
    check(town.grant && field.route_open? && $player.badges==prior &&
          state["achievements"]=={"HOENN"=>["STONE"],"KALOS"=>["CLIFF"]}, "scope of CLIFF changed")
    check(!town.grant && $claims.empty? &&
          $calls==Array.new(2,[:BLUE_KALOS_GRANT,"Grant",0]), "wrong TM39 identity or rematch")
    $items[:TM39].move=:ROCKTOMB; $accept=false
    check(!town.grant && !f.key?("cyllage_tm39_received") && field.route_open?, "full bag cleared CLIFF")
    $accept=true
    $reward_hook=-> { check(!town.grant,"Grant reward can reenter") }
    check(town.grant && !town.grant && $bag.quantity(:TM39)==1 && $calls.length==2, "TM39 not idempotent")
    # Model the authored boulder; coordinates and native movedEvents must agree.
    map_id=5902
    boulder=Event.new(field::BOULDER,"KALOS_R10_STRENGTH_BOULDER",map_id,*field::ORIGIN)
    reward=Event.new(id,name,map_id,x,y)
    map=Struct.new(:map_id,:events).new(map_id,{field::BOULDER=>boulder,id=>reward})
    $game_map=map
    $game_player=Actor.new(*field::STAND,8,boulder)
    $PokemonMap=Struct.new(:strengthUsed,:movedEvents).new(false,{})
    $bag.items[:HM04]=1
    $player.party.first.moves=[:STRENGTH]
    check(!field.prepare_push(boulder), "borrowed HM without local receipt")
    check(field.hm_guide && !field.hm_guide && $bag.quantity(:HM04)==1, "HM receipt duplicated")
    $player.party.first.fainted=true
    check(!field.prepare_push(boulder), "fainted party prepared push")
    $player.party.first.fainted=false
    check(!field.prepare_push(boulder.dup), "wrong boulder prepared")
    token=field.prepare_push(boulder)
    check(token && !field.authorized_push?(boulder,token), "push without Strength activation")
    $PokemonMap.strengthUsed=true
    check(field.authorized_push?(boulder,token) && !field.confirm_push(boulder,token), "movement credited early")
    $game_player.x+=1
    check(!field.authorized_push?(boulder,token), "stale actor position passed")
    $game_player.x-=1
    boulder.x,boulder.y=field::TARGET
    check(!field.confirm_push(boulder,token), "missing native movedEvents still passed")
    $PokemonMap.movedEvents[[map_id,field::BOULDER]]=field::TARGET
    check(field.confirm_push(boulder,token) && f["r10_boulder_moved"]==true, "real movement record refused")
    check(!field.side_reward,"remote actor received side reward")
    $game_player.facing=reward
    check(!field.side_reward,"incorrect TM73 move delivered")
    $items[:TM73].move=:THUNDERWAVE
    reward.name="UNRELATED_EVENT"
    check(!field.side_reward,"incorrect event identity delivered")
    reward.name=name
    $accept=false
    check(!field.side_reward && !f.key?("r10_tm73_received"),"full bag set reward")
    $accept=true
    $reward_hook=-> { check(!field.side_reward,"nested UI duplicated reward") }
    check(field.side_reward && !field.side_reward && $bag.quantity(:TM73)==1, "side reward not once")
    state["current"]="HOENN"
    check(!field.route_open? && !field.authorized_push?(boulder,token),"progress leaked outside Kalos")
  end
end
puts "KALOS_K05_SOURCE_GRANT_STRENGTH_OK cliff=kalos_only route10=guarded hm=local_move_and_party boulder=target_and_moved_events reward=1002:28,11_once grant=5057:905_exact_no_stale_victory"
