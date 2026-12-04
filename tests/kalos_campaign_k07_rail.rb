# Source-only check: station identity from registry; transfers and Surf are fixtures.
require "json"
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
REGISTRY=File.join(ROOT,"pinned-parent/qa/mapid_lab/kalos_lab_candidate.json")
class PokemonGlobalMetadata
  attr_accessor :blue_regions
end
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosRoute12Surf
  def self.route_open?(require_mega)
    $surf_queries << require_mega
    $surf_allowed
  end
end
module BlueKalosCoumarineCoast
  def self.flags; BlueKalosOpening.flags; end
end
require_relative "../scripts/regions/KalosCoumarineRail"
Command=Struct.new(:code,:parameters)
Portal=Struct.new(:id,:map_id,:name,:x,:y,:list)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event,:can_travel) do
  def pbFacingEvent(_); event; end
  def can_map_transfer_with_follower?; can_travel; end
end
Temp=Struct.new(:player_transferring)
def _INTL(text,*); text; end
def pbMessage(*); nil; end
def pbConfirmMessage(*)
  $prompts+=1
  hook,$confirm_hook=$confirm_hook,nil
  hook.call if hook
  $confirm
end
def check(ok,label); raise label unless ok; end
def setup(direction,from,to)
  $PokemonGlobal=PokemonGlobalMetadata.new
  $PokemonGlobal.blue_regions={"version"=>1,"current"=>"KALOS"}
  name,tile,arrival=BlueKalosCoumarineRail::PLATFORMS.fetch(direction)
  portal=Portal.new(2,from,name,*tile,[Command.new(111,[]),Command.new(201,[0,to,*arrival,2,0])])
  $game_map=Map.new(from,{2=>portal})
  $game_player=Actor.new(portal,true)
  $game_temp=Temp.new(false)
  $surf_queries=[]; $surf_allowed=false
  $confirm=true; $confirm_hook=nil; $prompts=0
  portal
end
rail=BlueKalosCoumarineRail
maps=JSON.parse(File.read(REGISTRY)).fetch("maps")
pairs=maps.select { |m| %w[COUMARINE_ESTACAO_MARINA COUMARINE_ESTACAO_ALTA].include?(m.fetch("symbol")) }
check(pairs.size==2,"canonical station identity not unique")
ids=pairs.to_h { |row| [row.fetch("symbol"),row.fetch("id")] }
marina=ids.fetch("COUMARINE_ESTACAO_MARINA"); high=ids.fetch("COUMARINE_ESTACAO_ALTA")
check(rail::MAPID_LAB_STATIONS=={hill:[marina,high],harbor:[high,marina]},"runtime pair diverges from pinned registry")
Dir.mktmpdir("kalos-k07-stations-fixture") do |fixture|
  Dir.chdir(fixture) do
    FileUtils.mkdir_p("Data")
    [marina,high,23,25,999,5000,5003,5042,6000,9999,10000].each do |id|
      File.write(sprintf("Data/Map%03d.rxdata",id),"Source fixture: no game data")
    end
    portal=setup(:hill,marina,high)
    check(rail.station_transfer(:hill,$game_map) && !rail.board?(:hill) &&
          $surf_queries.empty? && $prompts==0,"missing readiness checked Surf/boarding")
    File.write(rail::READY_FILE,rail::READY_VALUE)
    check(!rail.board?(:hill) && $surf_queries==[true] && $prompts==0,"Surf bypassed in high-ID profile")
    $surf_allowed=true; $surf_queries.clear
    $confirm_hook=-> { $surf_allowed=false }
    check(!rail.board?(:hill) && $surf_queries==[true,true] && $prompts==1,
          "changed Surf state passed after confirmation")
    $surf_allowed=true; $surf_queries.clear; $prompts=0
    $game_player.can_travel=false
    check(!rail.board?(:hill) && $prompts==0,"follower restriction bypassed")
    $game_player.can_travel=true
    $game_player.event=portal.dup
    check(!rail.board?(:hill) && $prompts==0,"wrong faced station allowed")
    $game_player.event=portal
    $surf_queries.clear
    check(rail.board?(:hill) && $surf_queries==[true,true] && $prompts==1,
          "correct mounted transfer descriptor refused")
    $confirm_hook=-> { portal.list.last.parameters[1]=5042 }
    check(!rail.board?(:hill),"alternate registered Kalos ID consumed, expected exact station")
    [[marina,marina],[marina,23],[marina,999],[marina,5000],[marina,5003],
     [marina,5042],[marina,6000],[marina,9999],[marina,10000],[23,high],[high,marina]].each do |a,b|
      setup(:hill,a,b); $surf_allowed=true
      check(!rail.station_transfer(:hill,$game_map) && !rail.board?(:hill) && $prompts==0,
            "invalid pair #{a}->#{b} was accepted")
    end
    portal=setup(:hill,marina,high); $surf_allowed=true
    baseline=portal.list.last.parameters.dup
    portal.list.last.parameters[2]+=1
    check(!rail.board?(:hill), "wrong destination tile allowed")
    portal.list.last.parameters.replace(baseline)
    portal.list << portal.list.last
    check(!rail.board?(:hill), "duplicate Transfer Player allowed")
    portal.list.pop
    File.unlink(sprintf("Data/Map%03d.rxdata",high))
    check(!rail.board?(:hill), "missing destination fixture accepted")
    portal=setup(:harbor,high,marina)
    File.unlink(rail::READY_FILE)
    check(rail.board?(:harbor) && $surf_queries.empty?, "return escape blocked by forward story")
    $confirm=false
    check(!rail.board?(:harbor), "return cancellation still dispatched")
    setup(:hill,23,25)
    File.write(rail::READY_FILE,rail::READY_VALUE)
    check(rail.board?(:hill) && $surf_queries.empty?, "legacy pair lost independent fixture gate")
    setup(:harbor,25,23)
    check(rail.board?(:harbor) && $surf_queries.empty?, "legacy return no longer accepted")
  end
end
puts "KALOS_K07_SOURCE_RAIL_MAPID_OK canonical=5041_to_5040_and_return surf=before_after escape=preserved legacy=unchanged cross_block=denied"
