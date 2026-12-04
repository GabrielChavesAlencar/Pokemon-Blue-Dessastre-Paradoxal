# Pre-branch source proof: game engine and prior badges are isolated fixtures.
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata
  attr_accessor :blue_regions
end
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosAnistar
  def self.flags; BlueKalosOpening.flags; end
  def self.psychic_open?; $prior_authorized && !!flags; end
end
module BlueKalosLaverreGym
  def self.native_win?(*args)
    $fights << args
    $won
  end
end
%w[KalosLysandreEntry KalosLysandreWings KalosFlareHQ].each do |name|
  require_relative "../scripts/regions/#{name}"
end
Event=Struct.new(:id,:name,:map_id,:x,:y)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:event) do
  def pbFacingEvent(_); event; end
end
def _INTL(text,*); text; end
def pbMessage(text,*); $message=text; nil; end
def pbConfirmMessage(*)
  hook,$on_confirm=$on_confirm,nil
  hook.call if hook
  $confirm
end
def check(ok,label); raise label unless ok; end
cafe=BlueKalosLysandreEntry
wings=BlueKalosLysandreWings
hq=BlueKalosFlareHQ
pairs=[[cafe::SHELF_EVENT,"kalos_lysandre_entry.py","shelf"],
       [hq::DOSSIER_EVENT,"kalos_flare_hq.py","dossier"]]
pairs.each do |(id,name,x,y),file,callback|
  source=File.read(File.join(ROOT,"scripts/regions",file))
  check(source.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"#{callback}\")").length==1,
        "pre-branch real source binding no longer matches")
end
Dir.mktmpdir("kalos-k11-prebranch-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions={"version"=>1,"current"=>"KALOS"}
    local=BlueKalosOpening.flags
    $game_player=Actor.new(nil)
    $prior_authorized=false; $won=true; $confirm=true; $on_confirm=nil; $fights=[]
    maps=pairs.each_with_index.map do |((id,name,x,y),_,_),i|
      n=5925+i # Isolated synthetic MapIDs.
      Map.new(n,{id=>Event.new(id,name,n,x,y)})
    end
    face=lambda do |map|
      $game_map=map
      $game_player.event=map.events.values.first
    end
    face.call(maps.first)
    FileUtils.mkdir_p("Data")
    [cafe,wings,hq].each { |mod| File.write(mod::READY_FILE,mod::READY_VALUE) }
    check(!cafe.cafe_open? && !cafe.shelf && !cafe.battle(:server),
          "fixture skipped prior campaign")
    $prior_authorized=true
    check(cafe.cafe_open? && !cafe.shelf && !cafe.lab_open? && $fights.empty?,
          "cafe opened reception without its two staff wins")
    check(cafe.battle(:server) && !cafe.shelf && cafe.battle(:barista) && !cafe.battle(:barista),
          "staff outcome order/once failed")
    shelf=$game_player.event
    $game_player.event=shelf.dup
    check(!cafe.shelf && !cafe.lab_open?,"wrong shelf contact opened lab")
    $game_player.event=shelf
    $confirm=false
    check(!cafe.shelf && !cafe.lab_open?,"decline opened lab")
    $confirm=true
    $on_confirm=-> { $game_player.event=nil }
    check(!cafe.shelf && !cafe.lab_open?,"stale shelf confirmation opened lab")
    $game_player.event=shelf
    guard=cafe::TRAINERS[:server][2]
    $on_confirm=-> { local.delete(guard) }
    check(!cafe.shelf && !cafe.lab_open?,"lost staff receipt opened lab")
    check(cafe.battle(:server),"cannot retry staff")
    $on_confirm=-> { check(!cafe.shelf,"nested shelf interaction progressed") }
    check(cafe.shelf && !cafe.shelf && cafe.lab_open? && !wings.floor_open? &&
          !hq.archive_open?,"shelf opened more than reception")
    $won=false
    check(!cafe.battle(:lysandre) && !wings.floor_open?,"reception loss opened B1")
    $won=true
    check(cafe.battle(:lysandre) && wings.floor_open? && !wings.elevator_open? &&
          !wings.battle(:mable) && !hq.archive_open?,"first Lysandre wrongly bypassed lab")
    check(!wings.take_key(:west) && wings.battle(:aliana) && wings.take_key(:west) &&
          !wings.take_key(:west),"west terminal guard")
    check(wings.battle(:celosia) && !wings.take_key(:east) && wings.battle(:bryony) &&
          wings.take_key(:east) && !wings.elevator_open?,"east terminal guard")
    check(wings.battle(:mable) && !wings.elevator_open? && wings.lift_key &&
          wings.elevator_open? && hq.archive_open? && !hq.address_verified?,
          "credentials opened more than archive")
    face.call(maps.last)
    check(!hq.dossier && !hq.address_verified?,"dossier before Xerosic")
    check(hq.battle(:xerosic) && !hq.address_verified?, "Xerosic win substitute for dossier")
    dossier=$game_player.event
    $game_player.event=dossier.dup
    check(!hq.dossier && !hq.address_verified?,"copy of dossier moved story")
    $game_player.event=dossier
    dossier.x+=1
    check(!hq.dossier && !hq.address_verified?,"wrong dossier tile")
    dossier.x-=1
    check(hq.dossier && !hq.dossier && hq.address_verified? && !hq.hq_open?,
          "dossier not once or bypassed sentry")
    check(hq.battle(:sentry) && hq.hq_open? && !hq.inner_open? &&
          hq.battle(:lysandre) && hq.inner_open? && !hq.perimeter_clear? &&
          hq.battle(:west) && !hq.perimeter_clear? && hq.battle(:east) &&
          hq.perimeter_clear?,"HQ perimeter order lost")
    before=local.dup
    hq.deep_seal
    check(local==before && $message.include?("continua fechado") &&
          local.keys.none? { |key| /rainbow|xerneas|yveltal|climax|r18|legendary|variant/.match?(key) },
          "pre-branch proof invented choice or opened R18")
  end
end
puts "KALOS_K11_SOURCE_PREBRANCH_OK shelf=4103:12,4 dossier=4302:12,4 credentials=authored_logic deep_seal=closed xy_choice=untouched"
