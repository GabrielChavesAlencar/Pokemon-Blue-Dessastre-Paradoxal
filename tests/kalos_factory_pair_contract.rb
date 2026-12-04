# Contract fixture: run the production runtime without loading a game/save.
Pokemon = Struct.new(:species, :level, :form, :gender)
Trainer = Struct.new(:pokemon)
module GameData
  module TrainerType
    def self.back_sprite_filename(type)
      return nil if $art_missing
      return "Graphics/Trainers/GENERIC_back" if $art_fallback
      "Graphics/Trainers/#{type}_back"
    end
  end
  module Trainer
    def self.exists?(*); true; end
    def self.get(type, name, version)
      raise "wrong trainer" unless [type, name, version] == [:BLUE_KALOS_FACTORY_ALLY_F, "Serena", 0]
      ::Trainer.new([
        { species: :MEOWSTIC, level: 37, form: 1, gender: 1 },
        { species: :ABSOL, level: 37 },
        { species: :DELPHOX, level: 39 }
      ])
    end
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
module TrainerBattle
  def self.start_core(*teams)
    $launches << teams
    raise "double battle rules weren't installed" if $game_temp.battle_rules.empty?
    $game_temp.clear_battle_rules
    $PokemonGlobal.partner = $replacement if $replacement
    $outcome
  end
end

require_relative "../scripts/regions/KalosBallFactory"
F = BlueKalosBallFactory
def F.flags; $flags; end
def F.office_open?; true; end

def pbRegisterPartner(*)
  $PokemonGlobal.partner = $registration
  raise "registration interrupted" if $interrupt
end
def pbDeregisterPartner; $PokemonGlobal.partner = nil; end
def pbConfirmMessage(*); $offers += 1; $consent; end
def pbMessage(*); end
def _INTL(*parts); parts.first; end
def setBattleRule(*rules); $game_temp.battle_rules.merge!(active: rules); end
def assert(description)
  raise description unless yield
end

Evt = Struct.new(:id, :name, :map_id, :x, :y)
Map = Struct.new(:map_id, :events)
Player = Struct.new(:female) do
  def female?; female; end
end
Actor = Struct.new(:event) do
  def pbFacingEvent(strict)
    raise "non-strict contact" unless strict
    event
  end
end
Global = Struct.new(:partner, :bicycle, :surfing, :diving)
Temp = Struct.new(:battle_rules) do
  def clear_battle_rules; battle_rules.clear; end
end
c = Evt.new(3402, "KALOS_FACTORY_FLARE_CELOSIA", 5159, 7, 6)
b = Evt.new(3403, "KALOS_FACTORY_FLARE_BRYONY", 5159, 17, 6)
$game_map = Map.new(5159, { 3402 => c, 3403 => b })
$game_player = Actor.new(c)
assert("authored Celosia not recognized") { F.scientist_contact?(:celosia, $game_map, $game_player) }
assert("recognized unfaced Bryony") { !F.scientist_contact?(:bryony, $game_map, $game_player) }
$game_player.event = b
assert("authored Bryony not recognized") { F.scientist_contact?(:bryony, $game_map, $game_player) }
b.name = "FLARE_BRYONY"
assert("existing bare Bryony name was broken") { F.scientist_contact?(:bryony, $game_map, $game_player) }
b.name = "BAD_KALOS_FACTORY_FLARE_BRYONY"
assert("accepted arbitrary suffix match") { !F.scientist_contact?(:bryony, $game_map, $game_player) }
b.name = "KALOS_FACTORY_FLARE_BRYONY"
b.x = 18
assert("accepted wrong tile") { !F.scientist_contact?(:bryony, $game_map, $game_player) }
b.x = 17
b.map_id = 5160
assert("accepted event from another map") { !F.scientist_contact?(:bryony, $game_map, $game_player) }
b.map_id = 5159
$game_player.event = b.dup
assert("accepted non-identical faced event") { !F.scientist_contact?(:bryony, $game_map, $game_player) }
$game_player.event = c
assert("accepted transient map wrapper") { !F.scientist_contact?(:celosia, $game_map.dup, $game_player) }

$player = Player.new(false)
$PokemonGlobal = Global.new(nil, false, false, false)
$game_temp = Temp.new({})
$flags = { "starter" => "CHESPIN", "kalos_factory_admin_won" => true }
party = [Pokemon.new(:MEOWSTIC,37,1,1), Pokemon.new(:ABSOL,37,0,0), Pokemon.new(:DELPHOX,39,0,1)]
ally = F.factory_ally($flags, $player)
assert("player choice must preserve original Serena/Calem assignment") {
  ally == [:BLUE_KALOS_FACTORY_ALLY_F, "Serena", 0] &&
    F.factory_ally($flags, Player.new(true)) == [:BLUE_KALOS_FACTORY_ALLY_M, "Calem", 0]
}
$registration = [ally[0], ally[1], 1771, party, []]
assert("native five-field registration rejected") { F.ally_registration?($registration, ally) }
assert("native four-field registration rejected") { F.ally_registration?($registration.take(4), ally) }
assert("invalid native held-item structure accepted") { !F.ally_registration?($registration.take(4) + [false], ally) }
wrong = $registration.dup
wrong[3] = [party.first.dup, *party.drop(1)]
wrong[3][0].gender = 0
assert("wrong Meowstic gender accepted") { !F.ally_registration?(wrong, ally) }
wrong[3][0].gender = 1
wrong[3][0].form = 0
assert("wrong Meowstic form accepted") { !F.ally_registration?(wrong, ally) }
wrong[3][0].form = 1
wrong[3][0].level = 36
assert("wrong Meowstic level accepted") { !F.ally_registration?(wrong, ally) }

def uncredited?
  !F.won?($flags, :celosia) && !F.won?($flags, :bryony) && !$flags.key?(F::PAIR_RECEIPT)
end
$launches = []
$offers = 0
$consent = true
$art_missing = true
assert("missing exact partner art must not offer or start a battle") {
  !F.scientist_pair($flags, :celosia) && $offers.zero? && $launches.empty? &&
    $PokemonGlobal.partner.nil? && uncredited?
}
$art_missing = false
$art_fallback = true
assert("unrelated art must not qualify as Serena's exact back sprite") {
  !F.scientist_pair($flags, :celosia) && $offers.zero? && $launches.empty?
}
$art_fallback = false
$consent = false
assert("decline altered story or challenged opponents") {
  !F.scientist_pair($flags, :celosia) && $PokemonGlobal.partner.nil? && uncredited? && $launches.empty?
}
$consent = true
$interrupt = true
begin
  F.scientist_pair($flags, :celosia)
  raise "registration interruption was swallowed"
rescue RuntimeError => e
  raise unless e.message == "registration interrupted"
end
assert("partial registration leaked") { $PokemonGlobal.partner.nil? && uncredited? && $launches.empty? }
$interrupt = false
$replacement = [:OTHER]
$outcome = 1
assert("external replacement was lost or wrongly credited") {
  !F.scientist_pair($flags, :celosia) && $PokemonGlobal.partner.equal?($replacement) && uncredited?
}
$PokemonGlobal.partner = nil
$replacement = nil
$outcome = 2
assert("loss awarded completion or leaked owned state") {
  !F.scientist_pair($flags, :celosia) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? && uncredited?
}
$outcome = 1
assert("win did not award both scientists exactly once") {
  F.scientist_pair($flags, :celosia) && F.won?($flags, :celosia) && F.won?($flags, :bryony) &&
    $flags[F::PAIR_RECEIPT] == "Serena:0" && $PokemonGlobal.partner.nil?
}
assert("repeat launched another battle") {
  !F.scientist_pair($flags, :celosia) && $launches.length == 3 &&
    $launches.uniq == [[[:BLUE_KALOS_FACTORY_SCIENTIST, "Celosia", 0], [:BLUE_KALOS_FACTORY_SCIENTIST, "Bryony", 0]]]
}
puts "KALOS_FACTORY_PAIR_PRODUCTION_CONTRACT_OK"

module GameData
  module Item
    Entry = Struct.new(:id, :portion_name)
    def self.try_get(item); Entry.new(item, item.to_s); end
  end
end
Bag = Struct.new(:items, :blocked) do
  def quantity(item); items.fetch(item, 0); end
  def add_all(item, count)
    return false if blocked.include?(item)
    items[item] = quantity(item) + count
    true
  end
end
def F.factory_open?; true; end
def pbMessage(message)
  if $interrupt_gift && message == "Presidente: Você recebeu {1}."
    $interrupt_gift = false
    raise "gift message interrupted"
  end
end
$bag = Bag.new({}, [])
president = Evt.new(3404, "KALOS_FACTORY_PRESIDENCIA", $game_map.map_id, 12, 4)
$game_map.events[president.id] = president
assert("cannot restore or deliver away from presidency") { !F.president && !F.factory_safe? && $bag.items.empty? }
$game_player.event = president
$flags["kalos_factory_bryony_won"] = false
assert("cannot restore or deliver before both scientist victories") { !F.president && !F.factory_safe? && $bag.items.empty? }
$flags["kalos_factory_bryony_won"] = true
$bag.blocked = [:BIGNUGGET]
$interrupt_gift = true
begin
  F.president
  raise "gift UI interruption not exercised"
rescue RuntimeError => e
  raise unless e.message == "gift message interrupted"
end
assert("interruption must not forget already delivered gift") {
  F.factory_safe? && $flags["kalos_factory_master_ball_given"] && $bag.quantity(:MASTERBALL) == 1
}
assert("full pocket neither grants item nor writes receipt") {
  !F.president && $bag.quantity(:MASTERBALL) == 1 &&
    $bag.quantity(:BIGNUGGET).zero? && !$flags["kalos_factory_big_nugget_given"]
}
$bag.blocked.clear
assert("retry must deliver only the previously pending gift") {
  F.president && $flags["kalos_factory_big_nugget_given"] &&
    $bag.items == { MASTERBALL: 1, BIGNUGGET: 1 }
}
assert("repeated conversation cannot duplicate gifts") {
  !F.president && $bag.items == { MASTERBALL: 1, BIGNUGGET: 1 }
}
puts "KALOS_FACTORY_PRESIDENCY_REWARD_CONTRACT_OK"
