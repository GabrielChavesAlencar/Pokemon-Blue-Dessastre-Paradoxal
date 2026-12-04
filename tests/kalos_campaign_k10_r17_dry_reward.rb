# Source-only dry approach test. Does not mount a Mamoswine, terrain or engine.
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata
  attr_accessor :blue_regions
end
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosAutumnRoutes
  def self.flags; BlueKalosOpening.flags; end
  def self.open?; $dendemille_authorized; end # Prior independent dependency.
end
%w[KalosDendemille KalosFrostCavern KalosRoute17Trail].each do |name|
  require_relative "../scripts/regions/#{name}"
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
Bag=Struct.new(:items) do
  def quantity(id); items.fetch(id,0); end
end
module GameData
  class Item
    def self.try_get(_); Struct.new(:id).new($registered_item); end
  end
end
def _INTL(text,*); text; end
def pbMessage(*); nil; end
def pbReceiveItem(id)
  $attempts << id
  return false unless $space
  $bag.items[id]=$bag.quantity(id)+1 unless $pretend
  hook,$on_reward=$on_reward,nil; hook.call if hook
  true
end
def check(ok,label); raise label unless ok; end
trail=BlueKalosRoute17Trail
frost=BlueKalosFrostCavern
id,name,x,y=trail::RIDGE_FIND
source=File.read(File.join(ROOT,"scripts/regions/kalos_route17_trail.py"))
check(source.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"rare_candy\")").length==1,
      "reward binding does not match authored dry trail")
Dir.mktmpdir("kalos-k10-r17-reward-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions={"version"=>1,"current"=>"KALOS"}
    local=BlueKalosOpening.flags
    event=Event.new(id,name,5911,x,y)
    marker=Event.new(id,"R17_NORTH_MARKER",5910,14,5)
    station=Map.new(5910,{id=>marker}); approach=Map.new(5911,{id=>event})
    $game_map=approach
    $game_player=Actor.new(event)
    $bag=Bag.new({}); $attempts=[]
    $space=false; $pretend=false; $registered_item=:RARECANDY; $on_reward=nil
    $dendemille_authorized=true
    FileUtils.mkdir_p("Data")
    [BlueKalosDendemille,frost].each { |mod| File.write(mod::READY_FILE,mod::READY_VALUE) }
    %w[kalos_frost_guard_won kalos_frost_patrol_won kalos_frost_mable_won].each do |key|
      local[key]=true
    end
    local["kalos_frost_abomasnow_safe"]=true
    check(frost.crisis_resolved? && !trail.open? && !trail.rare_candy,"no approach marker still allowed")
    File.write(trail::READY_FILE,trail::READY_VALUE)
    $dendemille_authorized=false
    check(!trail.open? && !trail.rare_candy,"closed upstream still allowed")
    $dendemille_authorized=true
    local["kalos_frost_abomasnow_safe"]=false
    check(!trail.open? && !trail.rare_candy,"unrescued Abomasnow still allowed")
    local["kalos_frost_abomasnow_safe"]=true
    check(trail.open? && $attempts.empty?,"dry trail after true rescue closed or rewarded early")
    $game_map=station; $game_player.event=marker
    check(!trail.rare_candy && $attempts.empty?,"same index at outpost was accepted")
    $game_map=approach; $game_player.event=event.dup
    check(!trail.rare_candy && $attempts.empty?,"copy of faced find event accepted")
    $game_player.event=event
    event.y=y+1
    check(!trail.rare_candy && $attempts.empty?,"moved find accepted")
    event.y=y
    $registered_item=:POTION
    check(!trail.rare_candy && $attempts.empty?,"wrong actual item identity given")
    $registered_item=:RARECANDY
    check(!trail.rare_candy && !local.key?("r17_ridge_rare_candy"),"full bag wrote receipt")
    $space=true; $pretend=true
    check(!trail.rare_candy && !local.key?("r17_ridge_rare_candy"),"success without +1 wrote receipt")
    $pretend=false
    $on_reward=-> { check(!trail.rare_candy,"reward callback reentry granted extra candy") }
    before=local.keys.sort
    check(trail.rare_candy && !trail.rare_candy && $bag.quantity(:RARECANDY)==1 &&
          $attempts.length==3 &&
          local.keys.sort==(before+["r17_ridge_rare_candy"]).sort,
          "reward duplicated or changed unrelated story state")
    state["current"]="HOENN"
    check(!trail.open? && !trail.rare_candy,"cross-region permission leaked")
  end
end
puts "KALOS_K10_SOURCE_R17_DRY_REWARD_OK frost_marker_and_rescue=required find=3902:8,4_only candy=one_receipt mount=not_activated"
