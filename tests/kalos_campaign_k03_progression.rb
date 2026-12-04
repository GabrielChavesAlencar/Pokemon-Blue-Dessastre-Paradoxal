# Exercise real campaign handlers with instrumented UI, party and battle boundaries.
require "json"
require "tmpdir"
require "fileutils"
ROOT = File.expand_path("..", __dir__)
class PokemonGlobalMetadata; end
module BlueRegionData
  REGISTRY = JSON.parse(File.read(File.join(ROOT, "site/public/data/regions.json")))
end
require_relative "../scripts/battle_polish/Regions"
require_relative "../scripts/regions/KalosOpeningStory"
require_relative "../scripts/regions/KalosOpeningBattle"
require_relative "../scripts/regions/KalosPostViola"
module GameData
  class Species
    def self.try_get(id); Struct.new(:name).new(id.to_s); end
  end
  class Item
    def self.try_get(id); id == :TM83 ? Struct.new(:move).new($tm_move) : nil; end
  end
end
module TrainerBattle
  def self.start(*args); $fights << args; $win; end
end
Pokemon = Struct.new(:species,:egg,:fainted) do
  def egg?; egg; end
  def fainted?; fainted; end
end
Player = Struct.new(:party,:badges)
def _INTL(text,*); text; end
def pbMessage(text, options=nil, *)
  $messages << text
  options ? $pick : nil
end
def pbConfirmMessage(*); $confirm; end
def pbAddPokemonSilent(id, level)
  $adds << [id,level]
  return false unless $accept
  $player.party << Pokemon.new(id,false,false)
  true
end
def pbReceiveItem(id, quantity=1)
  $claims << [id,quantity]
  return false unless $accept
  $bag[id] += quantity
  true
end
def check(ok, label)
  raise label unless ok
end
def setup(region)
  $PokemonGlobal = PokemonGlobalMetadata.new
  $PokemonGlobal.blue_regions = BlueRegions.new_state(region)
  $player = Player.new([],Array.new(8,true))
  $adds=[]; $fights=[]; $messages=[]; $claims=[]
  $bag=Hash.new(0); $pick=0; $confirm=true; $accept=true; $win=false; $tm_move=:INFESTATION
  $PokemonGlobal.blue_regions
end
opening = BlueKalosOpening
battle = BlueKalosOpeningBattle
post = BlueKalosPostViola
Dir.mktmpdir("kalos-k03-source") do |fixture|
  Dir.chdir(fixture) do
    [:CHESPIN,:FENNEKIN,:FROAKIE].each_with_index do |species, pick|
      s=setup("KALOS")
      before=$player.badges.dup
      s["achievements"]["JOHTO"]=["HIVE"]
      check(!opening.route2_open? && !post.r04_open? &&
            opening.mother && !opening.route2_open?, "gate before Letter")
      $pick=3
      check(!opening.aquacorde_plaza && $adds.empty?, "decline selected a starter")
      $pick=pick; $confirm=false
      check(!opening.aquacorde_plaza && $adds.empty?, "unconfirmed starter")
      $confirm=true
      check(opening.aquacorde_plaza && $adds==[[species,5]] &&
            opening.flags["starter"]==species.to_s, "selected wrong starter")
      check(!opening.aquacorde_plaza && $adds.length==1 && !opening.route2_open?, "duplicate starter/premature gate")
      check(opening.mother && opening.route2_open? && opening.mother &&
            !opening.aquacorde_plaza && $adds.length==1, "Letter state did not persist")
      $player.party.first.fainted=true
      check(!opening.route2_open? && !opening.route2_supplies, "fainted party crossed")
      $player.party.first.fainted=false
      $accept=false
      check(!opening.route2_supplies && $bag[:POKEBALL]==0, "full bag erroneously rewarded")
      $accept=true
      check(opening.route2_supplies && !opening.route2_supplies && $bag[:POKEBALL]==10, "duplicate/missing Route 2 gift")
      check($player.badges==before && s["achievements"]=={"JOHTO"=>["HIVE"]}, "mutated foreign badges")
    end
    s=setup("JOHTO")
    visitor=Pokemon.new(:TOTODILE,false,false); $player.party=[visitor]
    check(!opening.aquacorde_plaza && !battle.viola && !post.r04_open?, "left Kalos but kept progression")
    s["current"]="KALOS"
    check(opening.aquacorde_plaza && opening.mother && $player.party==[visitor] &&
          $player.party.first.equal?(visitor) && $adds.empty?, "visitor team replaced")
    check(!post.r04_open? && !battle.viola && $fights.empty?, "battle without readiness")
    FileUtils.mkdir_p("Data")
    File.write(battle::READY_FILE,"WRONG")
    check(!battle.viola && $fights.empty?, "bad marker accepted")
    File.rename(battle::READY_FILE,"Data/marker-target.txt")
    File.write("Data/marker-target.txt",battle::READY_VALUE)
    File.symlink("marker-target.txt",battle::READY_FILE)
    check(!battle.viola && $fights.empty?, "symlink readiness accepted")
    File.unlink(battle::READY_FILE)
    File.write(battle::READY_FILE,battle::READY_VALUE)
    check(!battle.viola && !post.r04_open? && !opening.flags.key?("viola_defeated"),
          "loss awarded Viola's badge")
    $win=true; $tm_move=:SOMETHING_ELSE
    before=$player.badges.dup
    check(battle.viola && post.r04_open? && opening.flags["viola_defeated"]==true &&
          s["achievements"]=={"KALOS"=>["BUG"]} && $player.badges==before &&
          $claims.empty?, "win or shared TM behavior changed")
    check($fights==Array.new(2,[:BLUE_KALOS_VIOLA,"Viola",0]), "Viola/variant not exact")
    $tm_move=:INFESTATION; $accept=false
    check(!battle.viola && !opening.flags.key?("viola_tm83_received"), "full bag set a receipt")
    $accept=true
    check(battle.viola && !battle.viola && $bag[:TM83]==1 && $fights.length==2,
          "TM retry duplicated item or battle")
    # In-memory serialization only. Never open/read a game or user's save.
    $PokemonGlobal.blue_regions=Marshal.load(Marshal.dump(s))
    check(post.r04_open? && !battle.viola && $bag[:TM83]==1, "roundtrip lost badge/reward state")
  end
end
puts "KALOS_K03_SOURCE_PROGRESSION_OK starters=3 letter=once route2_reward=once visitor=unchanged viola=loss_and_win bug=scoped tm=guarded_retry"
