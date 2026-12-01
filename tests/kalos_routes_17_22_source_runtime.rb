# Use actual gate scripts, but only fake data and a stub native effect.
# This is not a run of Essentials, Windows, Android, or an installed map.
require "tmpdir"

ROOT = File.expand_path("..", __dir__)
%w[KalosFrostCavern KalosRoute17Trail KalosFinalRoutes].each do |name|
  require File.join(ROOT, "scripts", "regions", name)
end
require File.join(ROOT, "scripts", "battle_polish", "RegionalPolicy")

def expect(value, label)
  raise "Kalos source gate failed: #{label}" unless value
end

module BlueKalosDendemille
  def self.flags
    $r17_local
  end

  def self.open?
    true # Excluded prerequisite for the Frost Cavern gate under test.
  end
end

module BlueKalosSnowbelleGym
  def self.flags
    $r22_local
  end

  def self.iceberg_open?
    $iceberg_valid
  end
end

module BlueKalosOpening
  def self.regional_state
    $kalos_state
  end
end

module GameData
  class Item
    def self.try_get(id)
      return WaterfallHM.new if id == :HMWATERFALL
      nil
    end
  end
end

class WaterfallHM
  def is_HM?
    true
  end

  def move
    :WATERFALL
  end
end

class PartyMon
  attr_reader :name
  def initialize(name, learned)
    @name, @learned = name, learned
  end

  def hasMove?(move)
    @learned && move == :WATERFALL
  end

  def egg?
    false
  end

  def fainted?
    false
  end
end

class TestBag
  attr_accessor :item_present
  def has?(id)
    @item_present && id == :HMWATERFALL
  end
end

class DirectStockEffect
  def pbAscendWaterfall
    $native_calls += 1
    $PokemonGlobal.ascending_waterfall = true
  end
end

# Single instance prepends the production wrapper to its singleton class, not
# to real global engine classes. The event itself calls the delegate below.
$effect = DirectStockEffect.new
$effect.singleton_class.prepend(BlueRegionalPolicy::DirectFieldEffects)

def pbAscendWaterfall
  $effect.pbAscendWaterfall
end

def _INTL(message, *_args)
  message
end

def pbMessage(_message)
  true
end

def pbConfirmMessage(_message)
  $confirm_hook.call if $confirm_hook
  true
end

def pbHiddenMoveAnimation(_pokemon)
  $animation_hook.call if $animation_hook
end

class StockMenu
  def triggerCanUseMove(*)
    :stock
  end

  def triggerUseMove(*)
    :stock
  end

  prepend BlueRegionalPolicy::HiddenMoves
end

class StockMapInteraction
  def pbWaterfall
    :stock
  end

  prepend BlueRegionalPolicy::FieldInteractions
end

Terrain = Struct.new(:waterfall)
TestPlayer = Struct.new(:x, :y, :direction, :pbFacingTerrainTag)
WorldFlags = Struct.new(:surfing, :ascending_waterfall, :descending_waterfall)
Beacon = Struct.new(:name, :map_id, :id, :x, :y)
MapEvents = Struct.new(:map_id, :events)

Dir.mktmpdir("kalos-source-gates") do |dir|
  Dir.chdir(dir) do
    Dir.mkdir("Data")
    $r17_local = {}
    expect(!BlueKalosRoute17Trail.open?, "R17 without local proof remains closed")
    File.write(BlueKalosRoute17Trail::READY_FILE, BlueKalosRoute17Trail::READY_VALUE)
    File.write(BlueKalosFrostCavern::READY_FILE, BlueKalosFrostCavern::READY_VALUE)
    $r17_local.merge!("kalos_frost_guard_won" => true, "kalos_frost_patrol_won" => true,
                      "kalos_frost_mable_won" => true)
    expect(!BlueKalosRoute17Trail.open?, "R17 does not open before rescue")
    $r17_local["kalos_frost_abomasnow_safe"] = true
    expect(BlueKalosRoute17Trail.open?, "R17 foot path opens on Frost Cavern rescue")
    $r17_local = nil
    expect(!BlueKalosRoute17Trail.open?, "R17 does not leak to another regional state")

    good = PartyMon.new("Apto", true)
    wrong = PartyMon.new("Não conhece", false)
    $player = Struct.new(:party).new([wrong, good])
    $r22_local = {}
    $iceberg_valid = false
    $kalos_state = {}
    $bag = TestBag.new
    $bag.item_present = true
    $PokemonGlobal = WorldFlags.new(true, false, false)
    $game_player = TestPlayer.new(22, 13, 8, Terrain.new(true))
    # All IDs and coordinates here are local test stand-ins, not allocations.
    beacon = Beacon.new("R22_NATIVE_WATERFALL_BEACON", 31, 4901, 22, 12)
    $game_map = MapEvents.new(31, {4901 => beacon})
    $native_calls = 0
    $animation_hook = $confirm_hook = nil
    menu, action = StockMenu.new, StockMapInteraction.new

    expect(!BlueKalosFinalRoutes.open?, "missing R22 proof")
    File.write(BlueKalosFinalRoutes::READY_FILE, BlueKalosFinalRoutes::READY_VALUE)
    expect(!BlueKalosFinalRoutes.open?, "R22 needs Wulfric/Iceberg")
    $iceberg_valid = true
    expect(BlueKalosFinalRoutes.open?, "authored route wrapper opens after badge")
    expect(!menu.triggerCanUseMove(:WATERFALL, good, false), "owning unregistered HM insufficient")
    expect(BlueKalosFinalRoutes.give_waterfall, "record existing real-style Waterfall item")
    expect(!menu.triggerCanUseMove(:WATERFALL, wrong, false), "cannot use another Pokémon on behalf of selection")
    expect(!menu.triggerUseMove(:WATERFALL, wrong), "menu does not delegate a different Pokémon")
    expect(!pbAscendWaterfall && $native_calls == 0, "direct native effect cannot bypass checked context")

    $game_player.direction = 2
    expect(!action.pbWaterfall && $native_calls == 0, "native position/facing checked")
    $game_player.direction = 8
    $confirm_hook = proc { $bag.item_present = false }
    expect(!action.pbWaterfall && $native_calls == 0, "licence after confirmation checked")
    $confirm_hook = nil
    $bag.item_present = true
    $animation_hook = proc { $PokemonGlobal.surfing = false }
    expect(!menu.triggerUseMove(:WATERFALL, good) && $native_calls == 0, "terrain state after animation checked")
    $animation_hook = nil
    $PokemonGlobal.surfing = true

    expect(menu.triggerCanUseMove(:WATERFALL, good, false), "valid selection allowed")
    expect(menu.triggerUseMove(:WATERFALL, good) && $native_calls == 1, "valid menu uses stock native delegate once")
    $PokemonGlobal.ascending_waterfall = false
    expect(!pbAscendWaterfall && $native_calls == 1, "temporary authorization not leaked")
    expect(action.pbWaterfall && $native_calls == 2, "valid terrain action uses same guarded delegate")
    $PokemonGlobal.ascending_waterfall = false
    expect(BlueKalosFinalRoutes.ascend_here(beacon) && $native_calls == 3, "beacon action uses same guarded delegate")
    $PokemonGlobal.ascending_waterfall = false
    beacon.map_id = 32
    expect(!BlueKalosFinalRoutes.waterfall_context?, "beacon from another map ignored")
    expect(pbAscendWaterfall && $native_calls == 4, "other contexts preserve original native behavior")
  end
end

puts "KALOS_R17_R22_SOURCE_RUNTIME_OK (stubs only; no native gameplay)"
