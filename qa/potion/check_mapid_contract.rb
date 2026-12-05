# frozen_string_literal: true
require "json"

module Settings
  RAGE_CANDY_BAR_CURES_STATUS_PROBLEMS = true
  REBALANCED_HEALING_ITEM_AMOUNTS = (ENV.fetch("POTION_TEST_REBALANCE") == "1")
end

module GameData
  class Item
    def self.get(id)
      raise "unrelated item: #{id}" unless [:POTION, :SUPERPOTION, :HYPERPOTION, :MAXPOTION].include?(id)
      new
    end
    def is_machine?; false; end
    def consumed_after_use?; true; end
  end
end

module PBDebug
  def self.log(_); end
end

class ProbeBattler
  def initialize(pokemon)
    @pokemon = pokemon
    @totalhp = pokemon.totalhp
    @hp = pokemon.hp
    @battle = Struct.new(:scene).new(PartyScene.new)
  end
  def pbThis; @pokemon.name; end
  def hp; @hp; end
  def hp=(hp)
    @hp = hp
    @pokemon.hp = hp
  end
end

class Bag
  attr_reader :removed
  def initialize; @removed = []; end
  def quantity(_item); 50 - @removed.length; end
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
  def pbHPChanged(*); end
end

def need(value, message)
  raise message unless value
end

def battle_allowed?(id, pkmn, battler, scene)
  ItemHandlers.triggerCanUseInBattle(id, pkmn, battler, nil, true, nil, scene, false)
end

load ARGV.fetch(0)
scene = PartyScene.new
$bag = Bag.new
pkmn = Monster.new(61, 100, "Probe")
need(pbUseItemOnPokemon(:POTION, pkmn, scene) && pkmn.hp == 100 &&
     $bag.removed == [[:POTION, 1]], "stock 39 HP repro failed")
native_battle_can = [:POTION, :SUPERPOTION, :HYPERPOTION, :MAXPOTION].to_h do |id|
  [id, ItemHandlers::CanUseInBattle[id]]
end
unrelated = [:MAXPOTION, :FRESHWATER, :BERRYJUICE, :SWEETHEART].to_h do |id|
  [id, [ItemHandlers::UseOnPokemon[id], ItemHandlers::BattleUseOnPokemon[id]]]
end

load ARGV.fetch(1)
advertised = JSON.parse(File.read(ARGV.fetch(2))).transform_keys(&:to_sym)
need(BlueCampaign::FIXED_POTION_HP == advertised, "Potion policy differs from pinned bag descriptions")
native_battle_can.each do |id, native|
  need(ItemHandlers::CanUseInBattle[id].equal?(native), "#{id} changed native battle restrictions")
end
unrelated.each do |id, (field, battle)|
  need(ItemHandlers::UseOnPokemon[id].equal?(field) &&
       ItemHandlers::BattleUseOnPokemon[id].equal?(battle), "#{id} native handler changed")
end

advertised.each do |id, amount|
  scene = PartyScene.new
  $bag = Bag.new
  pkmn = Monster.new(61, 300, "Probe")
  need(pbUseItemOnPokemon(id, pkmn, scene) && pkmn.hp == 61 + amount &&
       scene.messages.last.include?("#{amount} points") &&
       $bag.removed == [[id, 1]], "#{id} field amount or consumption")
  pkmn.hp = 294
  need(pbUseItemOnPokemon(id, pkmn, scene) && pkmn.hp == 300 &&
       scene.messages.last.include?("6 points") && $bag.removed == [[id, 1], [id, 1]],
       "#{id} field missing-HP cap")
  [0, 300].each do |hp|
    pkmn.hp = hp
    need(!pbUseItemOnPokemon(id, pkmn, scene) && pkmn.hp == hp && $bag.removed.length == 2,
         "#{id} field revives or wastes an item")
  end

  # Exercise the stock battle dispatch both on the active battler and the
  # bench. ProbeBattler uses the donor's actual pbRecoverHP implementation.
  [false, true].each do |active|
    [[61, 61 + amount], [294, 300], [0, 0], [300, 300]].each do |(hp, target)|
      pkmn = Monster.new(hp, 300, "Probe")
      battler = active ? ProbeBattler.new(pkmn) : nil
      allowed = battle_allowed?(id, pkmn, battler, scene)
      need(allowed == (hp != target), "#{id} unexpected battle permission")
      ItemHandlers.triggerBattleUseOnPokemon(id, pkmn, battler, [], scene) if allowed
      need(pkmn.hp == target && (!battler || battler.hp == target), "#{id} wrong battle HP")
    end
  end
end

$bag = Bag.new
pkmn = Monster.new(10, 300, "Probe")
need(pbUseItemOnPokemon(:MAXPOTION, pkmn, scene) && pkmn.hp == 300,
     "Max Potion lost its full-heal effect")
pkmn = Monster.new(10, 300, "Probe")
battler = ProbeBattler.new(pkmn)
ItemHandlers.triggerBattleUseOnPokemon(:MAXPOTION, pkmn, battler, [], scene)
need(pkmn.hp == 300 && battler.hp == 300, "Max Potion lost its battle full heal")

puts "MAPID_POTION_CONTRACT_OK vanilla_field_gain=39 fixed=20,60,120 " \
     "field_consumption=1 battle_active_bench=1 cap_missing=1 full_fainted_refusal=1 " \
     "max_full_preserved=1 rebalance=#{ENV.fetch('POTION_TEST_REBALANCE')}"
