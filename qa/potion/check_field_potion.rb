# frozen_string_literal: true
module Settings
  RAGE_CANDY_BAR_CURES_STATUS_PROBLEMS = false
  REBALANCED_HEALING_ITEM_AMOUNTS = true
end
module GameData
  class Item
    def self.get(id)
      raise "wrong item" unless id == :POTION
      new
    end
    def is_machine?; false; end
    def consumed_after_use?; true; end
  end
end
class Bag
  attr_reader :removed
  def initialize
    @removed = []
  end
  def quantity(_item); 5 - @removed.length; end
  def has?(item); quantity(item) > 0; end
  def remove(item, qty = 1); @removed << [item, qty]; end
end
def _INTL(message, *args)
  message.gsub(/\{(\d+)\}/) { args[Regexp.last_match(1).to_i - 1].to_s }
end
def pbSEPlay(_); end
Monster = Struct.new(:hp, :totalhp, :name) do
  def able?; hp > 0; end
end
class PartyScene
  attr_reader :messages
  def initialize; @messages = []; end
  def pbDisplay(value); @messages << value; end
  def pbRefresh; end
  def pbClearAnnotations; end
  def pbHardRefresh; end
end
def need(value, message)
  raise message unless value
end

load ARGV.fetch(0)
$bag = Bag.new
scene = PartyScene.new
pkmn = Monster.new(61, 100, "Probe")
need(pbUseItemOnPokemon(:POTION, pkmn, scene) && pkmn.hp == 100 && $bag.removed == [[:POTION, 1]],
     "could not reproduce stock 39 HP gain")
other_ids = [:BERRYJUICE, :SWEETHEART, :RAGECANDYBAR, :SUPERPOTION, :HYPERPOTION, :MAXPOTION]
old = other_ids.to_h { |id| [id, ItemHandlers::UseOnPokemon[id]] }
battle = ItemHandlers::BattleUseOnPokemon[:POTION]
load ARGV.fetch(1)
need(other_ids.all? { |id| ItemHandlers::UseOnPokemon[id].equal?(old[id]) }, "unrelated field handler changed")
need(ItemHandlers::BattleUseOnPokemon[:POTION].equal?(battle), "battle handler changed")

$bag = Bag.new
scene = PartyScene.new
pkmn = Monster.new(61, 100, "Probe")
need(pbUseItemOnPokemon(:POTION, pkmn, scene) && pkmn.hp == 81 &&
     scene.messages.last.include?("20 points") && $bag.removed == [[:POTION, 1]],
     "field potion must restore exactly 20 and consume only one")
pkmn.hp = 94
need(pbUseItemOnPokemon(:POTION, pkmn, scene) && pkmn.hp == 100 &&
     scene.messages.last.include?("6 points") && $bag.removed.size == 2,
     "field potion must cap actual healing at missing HP")
need(!pbUseItemOnPokemon(:POTION, pkmn, scene) && $bag.removed.size == 2, "full HP consumed a Potion")
pkmn.hp = 0
need(!pbUseItemOnPokemon(:POTION, pkmn, scene) && pkmn.hp == 0 && $bag.removed.size == 2, "Potion revived or was consumed")
pkmn.hp = 61
battle.call(:POTION, pkmn, nil, [], scene)
need(pkmn.hp == 81, "battle potion does not heal 20")
puts "BLUE_FIELD_POTION_NATIVE_HANDLER_OK:REPRO39_FIXED20_CAP6_NO_WASTE_BATTLE20"
