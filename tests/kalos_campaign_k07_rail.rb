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
Command=Struct.new(:code,:parameters,:indent)
Portal=Struct.new(:id,:map_id,:name,:x,:y,:list)
Map=Struct.new(:map_id,:events)
module RPG
  Map=Struct.new(:width,:height,:events)
end
Page=Struct.new(:list)
DestinationPortal=Struct.new(:id,:name,:x,:y,:pages)
def load_data(path); $destinations.fetch(path); end
Actor=Struct.new(:event,:can_travel,:x,:y) do
  def pbFacingEvent(_); event; end
  def can_map_transfer_with_follower?; can_travel; end
end
Temp=Struct.new(:player_transferring)
GENERATED=JSON.parse(File.read(ENV.fetch("KALOS_RAIL_SOURCE_PAGES")))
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
  source=GENERATED.fetch(direction.to_s)
  list=source.fetch("commands").map { |code,indent,params| Command.new(code,params.dup,indent) }
  list[1].parameters[1]=to
  portal=Portal.new(2,from,name,*tile,list)
  $game_map=Map.new(from,{2=>portal})
  $game_player=Actor.new(portal,true,*source.fetch("standing"))
  $game_temp=Temp.new(false)
  uphill=GENERATED.fetch("hill")
  uphill_list=uphill.fetch("commands").map { |code,indent,params| Command.new(code,params.dup,indent) }
  uphill_list[1].parameters[1]=from
  destination=DestinationPortal.new(2, BlueKalosCoumarineRail::PLATFORMS[:hill][0],
                                    *uphill.fetch("platform"), [Page.new(uphill_list)])
  $destinations={sprintf("Data/Map%03d.rxdata",to) => RPG::Map.new(19,15,{2=>destination})}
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
GENERATED.each do |direction, row|
  _, tile, arrival = rail::PLATFORMS.fetch(direction.to_sym)
  check([row["from"],row["to"]] == rail::MAPID_LAB_STATIONS.fetch(direction.to_sym) &&
        row["platform"] == tile && row.fetch("commands").fetch(1).fetch(2)[2,2] == arrival,
        "generator and runtime disagree on #{direction}")
end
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
    $confirm_hook=-> { portal.list[1].parameters[1]=5042 }
    check(!rail.board?(:hill),"alternate registered Kalos ID consumed, expected exact station")
    [[marina,marina],[marina,23],[marina,999],[marina,5000],[marina,5003],
     [marina,5042],[marina,6000],[marina,9999],[marina,10000],[23,high],[high,marina]].each do |a,b|
      setup(:hill,a,b); $surf_allowed=true
      check(!rail.station_transfer(:hill,$game_map) && !rail.board?(:hill) && $prompts==0,
            "invalid pair #{a}->#{b} was accepted")
    end
    portal=setup(:hill,marina,high); $surf_allowed=true
    baseline=portal.list[1].parameters.dup
    portal.list[1].parameters[2]+=1
    check(!rail.board?(:hill), "wrong destination tile allowed")
    portal.list[1].parameters.replace(baseline)
    portal.list << portal.list[1]
    check(!rail.board?(:hill), "duplicate Transfer Player allowed")
    portal.list.pop
    portal.list[1].indent=0
    check(!rail.board?(:hill),"unconditional Transfer Player accepted")
    portal.list[1].indent=1
    portal.list[1].parameters[5]=1
    check(!rail.board?(:hill),"wrong authored arrival fade accepted")
    portal.list[1].parameters[5]=0
    File.unlink(sprintf("Data/Map%03d.rxdata",high))
    check(!rail.board?(:hill), "missing destination fixture accepted")
    portal=setup(:harbor,high,marina)
    File.unlink(rail::READY_FILE)
    check(rail.board?(:harbor) && $surf_queries.empty?, "return escape blocked by forward story")
    $confirm_hook=-> { $game_player.y+=1 }
    check(!rail.board?(:harbor) && $surf_queries.empty?, "return after leaving platform still dispatched")
    portal=setup(:harbor,high,marina)
    $confirm_hook=-> { portal.list[0].parameters[1]="BlueKalosCoumarineRail.board?(:hill)" }
    check(!rail.board?(:harbor),"return page changed to uphill while the player confirmed")
    setup(:harbor,high,marina)
    $confirm=false
    check(!rail.board?(:harbor), "return cancellation still dispatched")
    setup(:hill,23,25)
    File.write(rail::READY_FILE,rail::READY_VALUE)
    check(rail.board?(:hill) && $surf_queries.empty?, "legacy pair lost independent fixture gate")
    setup(:harbor,25,23)
    check(rail.board?(:harbor) && $surf_queries.empty?, "legacy return no longer accepted")
  end
end
puts "KALOS_K07_SOURCE_RAIL_MAPID_OK canonical=5041_to_5040_and_return surf=before_after escape=preserved return_page_exact=1 stale_platform_denied=1 legacy=unchanged cross_block=denied"
