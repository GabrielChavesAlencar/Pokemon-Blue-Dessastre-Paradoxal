# Source-only. Prior Mega receipts and the inventory are fixture data;
# this test mounts no maps, battle, games or native Fly policy.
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
module BlueKalosCoumarineCoast
  def self.flags; BlueKalosOpening.flags; end
end
%w[KalosShalourTower KalosTowerMega KalosCoumarineRail KalosCoumarineGym KalosRoute13Fly].each do |name|
  require_relative "../scripts/regions/#{name}"
end
RAIL=BlueKalosCoumarineRail
FLY=BlueKalosRoute13Fly
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
Bag=Struct.new(:items) do
  def has?(id); items.count(id)>0; end
end
module GameData
  class Item
    def self.try_get(id)
      m=$catalog[id]
      Struct.new(:move).new(m) if m
    end
  end
end
def face(map=nil)
  high,num,name,x,y=RAIL::SYCAMORE
  map ||= high
  e=Event.new(num,name,map,x,y)
  $game_map=Map.new(map,{num=>e})
  $game_player=Actor.new(e)
  e
end
def _INTL(s,*); s; end
def pbMessage(message)
  $dialogues << message
  work,$dialogue_hook=$dialogue_hook,nil
  work.call if work
end
def pbReceiveItem(id)
  $receives << id
  return false unless $bag_space
  $bag.items << id
  work,$receive_hook=$receive_hook,nil
  work.call if work
  true
end
def check(ok, label); raise label unless ok; end

producer=File.read(File.join(ROOT,"scripts/regions/kalos_coumarine_rail.py"))
mapid,num,name,x,y=RAIL::SYCAMORE
block=producer.split("ACTIONS = {",2).last.split('"COUMARINE_ESTACAO_MARINA": (',2).last.split('"COUMARINE_ALTA":',2).first
check(mapid==RAIL::MAPID_LAB_STATIONS[:hill].first &&
      block.scan("(#{num}, (#{x}, #{y}), \"#{name}\", \"fly_hm\")").length==1,
      "source event or approved MapID no longer matches Sycamore")

Dir.mktmpdir("kalos-k07-hm-source") do |sandbox|
  Dir.chdir(sandbox) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    local=BlueKalosOpening.flags
    local["shalour_korrina_won"]=true
    local[BlueKalosShalourTower::RIVAL_WIN]=true
    check(BlueRegions.award(state,"KALOS","RUMBLE"),"fixture lacks separately proven RUMBLE")
    trial=BlueKalosTowerMega::TRIAL_WIN
    $bag=Bag.new([])
    $catalog={HM02: :FLY, HMFLY: :FLY}
    $dialogues=[]; $receives=[]; $bag_space=false
    face
    check(!RAIL.fly_hm && $receives.empty?,"ready marker bypass")
    FileUtils.mkdir_p("Data")
    File.write(RAIL::READY_FILE,RAIL::READY_VALUE)
    check(!RAIL.fly_hm && $receives.empty?,"Mega tutorial bypass")
    local[trial]=true
    face(5038)
    check(!RAIL.fly_hm && $receives.empty?,"wrong high map number with same event")
    fake=face
    $game_player.event=fake.dup
    check(!RAIL.fly_hm && $receives.empty?,"detached event copy used")
    face(907)
    $dialogue_hook=-> { $game_map=$game_map.dup }
    check(!RAIL.fly_hm && $receives.empty?,"stale low-alias map handed out HM")
    face
    $dialogue_hook=-> { $bag=Bag.new([]) }
    check(!RAIL.fly_hm && $receives.empty?,"bag replaced during dialogue gained an HM")
    $dialogue_hook=-> { local.delete(trial) }
    check(!RAIL.fly_hm && $receives.empty?,"revoked tutorial accepted")
    local[trial]=true
    $dialogue_hook=-> { $catalog.replace({HM02: :SURF, HMFLY: :CUT}) }
    check(!RAIL.fly_hm && $receives.empty?,"changed machine catalogue wrote off-rule HM")
    $catalog={HM02: :FLY, HMFLY: :FLY}
    check(!RAIL.fly_hm && !local.key?(RAIL::FLY_KEY) && $receives==[:HM02],
          "full bag claimed local HM")
    $bag_space=true
    $dialogue_hook=-> { check(!RAIL.fly_hm,"same interaction reentered") }
    check(RAIL.fly_hm && !RAIL.fly_hm && local[RAIL::FLY_KEY]=="HM02" &&
          $bag.items==[:HM02] && $receives==[:HM02,:HM02] && FLY.fly_hm?(local),
          "placed one HM02 or receipt not readable")
    check(!FLY.route_open? && FLY.field_result==:unavailable,"HM receipt opened R13 or Fly policy")

    local.delete(RAIL::FLY_KEY)
    $bag=Bag.new([])
    $dialogue_hook=-> { $bag.items << :HMFLY }
    received_count=$receives.size
    check(RAIL.fly_hm && local[RAIL::FLY_KEY]=="HMFLY" &&
          $receives.size==received_count && $bag.items==[:HMFLY],
          "newly held existing alias caused a duplicate")
    local.delete(RAIL::FLY_KEY)
    $bag=Bag.new([])
    face
    $receive_hook=-> { $game_player=$game_player.dup }
    check(!RAIL.fly_hm && !local.key?(RAIL::FLY_KEY) && $bag.items==[:HM02],
          "post-award stale context created a false receipt")
    face(907)
    check(RAIL.fly_hm && !RAIL.fly_hm && $bag.items==[:HM02] && $receives.size==received_count+1,
          "legitimate old alias or re-contact did not acknowledge existing HM once")
  end
end
puts "KALOS_K07_SOURCE_SYCAMORE_HM02_OK authored_event=5041:2001 same_map_event_bag=true actual_tutorial_receipts=true aliases_no_duplicate=true no_field_fly_or_r12"
