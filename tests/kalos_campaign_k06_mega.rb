# The runtime trial is real; game engine, assets, Mega forms and counters are fixtures.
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
require_relative "../scripts/regions/KalosTowerMega"
module Settings
  MAX_PARTY_SIZE=6
end
module GameData
  class Item
    def self.try_get(id); id==:MEGARING ? Ring.new : id; end
    class Ring
      def has_flag?(tag); tag=="MegaRing"; end
    end
  end
  class Species
    def self.try_get(id); id; end
  end
  class Move
    def self.try_get(id); id; end
  end
end
class Pokemon
  attr_accessor :species,:level,:item,:shiny,:moves
  def initialize(species, level, *_)
    @species,@level,@moves=species,level,[]
  end
  def hasMegaForm?; $loan_form; end
  def learn_move(move); @moves << move; end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module TrainerBattle
  def self.start_core(*args)
    $fights << [args,$game_temp.battle_rules.dup,$player.party.dup]
    hook,$battle_hook=$battle_hook,nil
    hook.call if hook
    $outcome
  end
end
Player=Struct.new(:party)
Temp=Struct.new(:battle_rules) do
  def clear_battle_rules; battle_rules.clear; end
end
Stats=Struct.new(:mega_evolution_count)
Bag=Struct.new(:items) do
  def has?(id); items.include?(id); end
end
def _INTL(text,*); text; end
def pbMessage(*); nil; end
def pbConfirmMessage(text)
  return false unless text.start_with?("Começar")
  hook,$confirm_hook=$confirm_hook,nil; hook.call if hook
  $confirm
end
def pbReceiveItem(id)
  $delivery << id; $bag.items << id; true
end
def setBattleRule(*rules); $game_temp.battle_rules[:scenario]=rules; end
def check(ok,label); raise label unless ok; end
def expect_trial_error
  yield
  raise "expected battle fixture error"
rescue RuntimeError => e
  raise unless e.message=="fixture battle error"
end
def setup
  $PokemonGlobal=PokemonGlobalMetadata.new
  $PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
  $player=Player.new([Pokemon.new(:PIKACHU,15)])
  $player.party.first.item=:ORANBERRY
  $game_temp=Temp.new({})
  $stats=Stats.new(0)
  $delivery=[]; $fights=[]; $bag=Bag.new([])
  $battle_hook=nil; $confirm_hook=nil; $confirm=true; $loan_form=true; $outcome=1
  $PokemonGlobal.blue_regions
end
mega=BlueKalosTowerMega
Dir.mktmpdir("kalos-k06-tower-mega-source") do |fixture|
  Dir.chdir(fixture) do
    state=setup
    original=$player.party
    original_bytes=Marshal.dump(original)
    local=BlueKalosOpening.flags
    FileUtils.mkdir_p("Data")
    File.write(mega::READY_FILE,mega::READY_VALUE)
    check(!mega.stairs_open? && !mega.korrina && $delivery.empty?, "fresh campaign reached trial")
    local["shalour_korrina_won"]=true
    check(BlueRegions.award(state,"KALOS","RUMBLE") && !mega.stairs_open?, "RUMBLE alone bypassed rival")
    local[BlueKalosShalourTower::RIVAL_WIN]=true
    check(mega.stairs_open? && !mega.tutorial_complete?, "bad prior branch gates")
    $loan_form=false
    check(!mega.korrina && $delivery.empty? && $fights.empty?, "unsupported stock form was bypassed")
    $loan_form=true; $confirm=false
    check(!mega.korrina && $delivery==[:MEGARING] && $fights.empty?, "decline or stock ring wrong")
    $confirm=true
    $confirm_hook=-> { $game_temp.battle_rules[:external]="pending" }
    check(!mega.korrina && $fights.empty? && $game_temp.battle_rules=={external:"pending"},
          "foreign rules from dialogue overwritten")
    $game_temp.battle_rules.clear
    $outcome=2
    $battle_hook=-> { $stats.mega_evolution_count+=1 }
    check(!mega.korrina && !mega.tutorial_complete? && $player.party.equal?(original),
          "loss with Mega counted")
    $outcome=1
    check(!mega.korrina && !mega.tutorial_complete? && $player.party.equal?(original),
          "win without Mega counted")
    $battle_hook=-> { $stats.mega_evolution_count="noninteger" }
    check(!mega.korrina && !mega.tutorial_complete?, "invalid counter counted or raised")
    $stats.mega_evolution_count=1
    $battle_hook=-> { raise "fixture battle error" }
    expect_trial_error { mega.korrina }
    check($player.party.equal?(original) && $game_temp.battle_rules.empty?,
          "owned rules or party not restored after error")
    $battle_hook=-> { $game_temp.battle_rules.replace({external:"new directive"}); raise "fixture battle error" }
    expect_trial_error { mega.korrina }
    check($player.party.equal?(original) && $game_temp.battle_rules=={external:"new directive"},
          "foreign rules lost after error")
    $game_temp.battle_rules.clear
    old_temp=$game_temp
    $battle_hook=-> {
      $stats.mega_evolution_count+=1
      $game_temp=Temp.new({external:"new context"})
    }
    check(!mega.korrina && !mega.tutorial_complete? && $player.party.equal?(original) &&
          $game_temp.battle_rules=={external:"new context"},"changed temp granted progress or erased rules")
    $game_temp=old_temp; old_temp.battle_rules.clear
    old_player=$player
    visitor=Player.new([Pokemon.new(:EEVEE,20)])
    visitor_party=visitor.party
    $battle_hook=-> { $stats.mega_evolution_count+=1; $player=visitor }
    check(!mega.korrina && !mega.tutorial_complete? && old_player.party.equal?(original) &&
          visitor.party.equal?(visitor_party),"changed player received proof or party overwritten")
    $player=old_player
    $battle_hook=-> {
      active=$player.party.fetch(0)
      check(!mega.trial($player,active),"nested trial ran")
      $stats.mega_evolution_count+=1
    }
    check(mega.korrina && mega.tutorial_complete? && !mega.korrina &&
          $player.party.equal?(original) && Marshal.dump(original)==original_bytes &&
          $game_temp.battle_rules.empty? && $delivery==[:MEGARING] &&
          local["tower_ring_received"]==true && !local.key?("tower_lucario_received"),
          "successful trial was not once, or changed party/inventory")
    check($fights.all? { |args,rules,party|
      active=party.first
      args==[:BLUE_KALOS_TOWER_SUCCESSOR,"Korrina",0] &&
        rules=={scenario:["single","nopartner","canLose","cannotRun","noExp","noMoney","outcome",-1]} &&
        party.length==1 && active.species==:LUCARIO && active.level==32 &&
        active.item==:LUCARIONITE && active.moves==mega::MOVES
    },"loan, opponent or battle rules modified")
  end
end
puts "KALOS_K06_SOURCE_MEGA_TRIAL_OK loan=original_rules physical_mega=unproven party=restored foreign_rules=kept win_and_counter=required"
