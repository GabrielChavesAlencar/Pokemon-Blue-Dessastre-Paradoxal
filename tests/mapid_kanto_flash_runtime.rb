# Runtime contract with native-shaped stubs; does not launch or modify the game.
root = File.expand_path("..", __dir__)
ARGV.replace(%w[scripts/battle_polish/Regions.rb scripts/battle_polish/RegionalPolicy.rb
                site/public/data/regions.json].map { |p| File.join(root,p) })
module MenuHandlers
  ITEMS = {}
  def self.add(menu, key, command); ITEMS[[menu,key]] = command; end
end
class PokemonSystem
  def from_current_menu_theme(data, default = nil); "fixture/#{default || data}"; end
end
require_relative "kanto_hm_gate_runtime"
class PokemonGlobalMetadata
  attr_accessor :pcItemStorage, :flashUsed
end
class Trainer
  attr_accessor :pokedex
end
class Bag
  def quantity(item); @items.count(item); end
  def remove(item); @items.delete(item); end
end
module GameData
  module Item
    Row = Struct.new(:id,:move,:kind) { def is_HM?; kind == :hm; end }
    ROWS = {
      HM05: Row.new(:HM05,:WATERFALL,:hm),
      HMFLASH: Row.new(:HMFLASH,:FLASH,:hm),
      TM70: Row.new(:TM70,:FLASH,:tr)
    }
    def self.try_get(item); ROWS[item]; end
    def self.each(&block); ROWS.each_value(&block); end
  end
end
module HiddenMoveHandlers
  def self.triggerCanUseMove(move, pkmn, showmsg)
    move == :FLASH && pbCheckHiddenMoveBadge(1,showmsg) &&
      $game_map.metadata.dark_map && !$PokemonGlobal.flashUsed
  end
  def self.triggerUseMove(move, pkmn)
    return false unless triggerCanUseMove(move,pkmn,false)
    raise "must use the original Voltorb" unless pkmn.equal?($voltorb)
    $PokemonGlobal.flashUsed = true
  end
end
module BlueKantoPilot
  def self.kanto_current?; $PokemonGlobal.blue_regions["current"] == "KANTO"; end
  def self.kanto_map_id(source); {21=>308}.fetch(source); end
  def self.progress; $PokemonGlobal.blue_regions; end
  def self.t(_english, portuguese); portuguese; end
end
def pbReceiveItem(item)
  return false if $injected_full_bag
  $bag.add(item)
  true
end
def pbCanUseHiddenMove?(pokemon, move)
  HiddenMoveHandlers.triggerCanUseMove(move,pokemon,true)
end
def pbConfirmUseHiddenMove(*); true; end
def pbUseHiddenMove(pokemon, move)
  HiddenMoveHandlers.triggerUseMove(move,pokemon)
end
load File.join(root, "scripts/regions/KantoK04Field.rb")
Deck = Struct.new(:count) { def owned_count(region); raise unless region == 0; count; end }
Map = Struct.new(:map_id, :metadata)
Metadata = Struct.new(:dark_map)
Temp = Struct.new(:darkness_sprite)
Darkness = Struct.new(:disposed) { def disposed?; disposed; end }
Menu = Struct.new(:closed) { def pbEndScene; self.closed = true; end }
class VoltseonMenu
  attr_reader :hidden, :shown
  def pbHideMenu; @hidden = true; end
  def pbShowMenu; @shown = true; end
  def pbEndScene; raise "only the Voltseon loop may dispose the scene"; end
end

Dir.mktmpdir("mapid-kanto-flash") do |dir|
  Dir.chdir(dir) do
    File.write("Kanto pilot.json", "{}")
    $PokemonGlobal = PokemonGlobalMetadata.new
    $PokemonGlobal.blue_regions = BlueRegions.new_state("KANTO")
    $game_map = Map.new(309,Metadata.new(false))
    $game_temp = Temp.new(Darkness.new(false))
    $bag = Bag.new
    $bag.add(:HM05)
    $bag.add(:TM70)
    $voltorb = TestPokemon.new(:FLASH)
    $player = Trainer.new([$voltorb])
    $player.pokedex = Deck.new(10)
    action = MenuHandlers::ITEMS.fetch([:pause_menu,:blue_kanto_flash])
    check(!BlueKantoPilot.route2_flash, "wrong map awarded Flash")
    $game_map.map_id = 308
    $player.pokedex.count = 9
    check(!BlueKantoPilot.route2_flash && !$bag.has?(:HMFLASH), "new save was given HM at 9")
    $player.pokedex.count = 10
    $injected_full_bag = true
    check(!BlueKantoPilot.route2_flash && BlueKantoPilot.progress["pilot_items"].empty?,
          "failed reward marked as granted")
    $injected_full_bag = false
    check(BlueKantoPilot.route2_flash && $bag.quantity(:HMFLASH) == 1, "10 did not award correct HM")
    check(BlueKantoPilot.route2_flash && $bag.quantity(:HMFLASH) == 1, "repeated grant")
    check($bag.quantity(:HM05) == 1 && $bag.quantity(:TM70) == 1, "other items mutated")

    $game_map.metadata.dark_map = true
    check(!action["condition"].call, "menu without Thunder")
    BlueRegions.award($PokemonGlobal.blue_regions,"KANTO","BOULDER")
    $PokemonGlobal.blue_regions["achievements"]["HOENN"] = ["THUNDER", "DYNAMO"]
    check(!action["condition"].call, "wrong badge accepted")
    BlueRegions.award($PokemonGlobal.blue_regions,"KANTO","THUNDER")
    $bag.remove(:HMFLASH)
    check(BlueRegionalPolicy.field_result(:FLASH) == :hm && !action["condition"].call,
          "Waterfall/TM70 substituted for Flash HM")
    $bag.add(:HMFLASH)
    $game_map.metadata.dark_map = false
    check(!action["condition"].call, "menu shown on a bright map")
    $game_map.metadata.dark_map = true
    $voltorb.fainted = true
    check(!action["condition"].call, "fainted Voltorb accepted")
    $voltorb.fainted = false
    $voltorb.egg = true
    check(!action["condition"].call, "egg accepted")
    $voltorb.egg = false
    $game_temp.darkness_sprite = Darkness.new(true)
    check(!action["condition"].call, "menu offered when darkness sprite disposed")
    $game_temp.darkness_sprite = Darkness.new(false)
    $player.party.replace([TestPokemon.new(:SPLASH)])
    check(!action["condition"].call, "incompatible party accepted")
    $player.party.replace([$voltorb])
    check(action["condition"].call, "Voltorb with no equipped Flash should expose action")
    menu = Menu.new(false)
    check(action["effect"].call(menu) && menu.closed && $PokemonGlobal.flashUsed,
          "native field use did not run")
    check(!$voltorb.hasMove?(:FLASH) && $bag.quantity(:HMFLASH) == 1 &&
          !action["condition"].call, "Flash mutated moves/items or remained actionable after use")

    $PokemonGlobal.flashUsed = false
    custom = VoltseonMenu.new
    check(action["effect"].call(custom) && custom.hidden && !custom.shown &&
          $PokemonGlobal.flashUsed, "bundled menu did not hand off close correctly")
    sys = PokemonSystem.new
    check(sys.from_current_menu_theme("menu_blue_kanto_flash") == "fixture/menu_bag" &&
          sys.from_current_menu_theme("menu_party") == "fixture/menu_party",
          "only the custom Flash entry needs an existing theme icon")

    # Repair genuinely flagged old rewards without treating arbitrary
    # Waterfall possession or the previous grant as Flash ownership.
    $PokemonGlobal.blue_regions = BlueRegions.new_state("KANTO")
    $PokemonGlobal.blue_regions["pilot_items"] = ["KANTO_021_FLASH_AIDE"]
    $player.pokedex.count = 9
    $bag.remove(:HMFLASH)
    check(BlueKantoPilot.route2_flash && $bag.quantity(:HMFLASH) == 1 && $bag.quantity(:HM05) == 1,
          "legacy Waterfall receipt not repaired independently")
    $bag.remove(:HMFLASH)
    $PokemonGlobal.pcItemStorage = Struct.new(:items).new([[:HMFLASH,1],[:HM05,1]])
    check(BlueKantoPilot.route2_flash && !$bag.has?(:HMFLASH), "stored Flash was awarded twice")
    $PokemonGlobal.blue_regions = BlueRegions.new_state("KANTO")
    check(BlueKantoPilot.route2_flash && !$bag.has?(:HMFLASH), "old unmarked PC Flash was duplicated")
    $PokemonGlobal.blue_regions["current"] = "HOENN"
    check(!action["condition"].call && !BlueKantoPilot.route2_flash, "Kanto command leaked to Hoenn")
  end
end
puts "MAPID_KANTO_FLASH_RUNTIME_OK badge=KANTO:THUNDER teaching=metadata field_without_move=1 legacy_repair=1"
