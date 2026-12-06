# Isolated source checks of the existing Johto DayCare runtime, no real files/saves.
module BlueJohtoGoldenrod
  def self.progress
    $flags
  end
end
PartyMon = Struct.new(:name) do
  def able?; true; end
  def egg?; false; end
  def shadowPokemon?; false; end
end
Player = Struct.new(:party, :money) do
  def party_full?; party.length >= 6; end
end
Slot = Struct.new(:pokemon, :cost) do
  def filled?; !pokemon.nil?; end
  def choice_text; pokemon.name; end
  def reset; self.pokemon = nil; end
  def deposit(candidate); self.pokemon = candidate; end
end
class DayCare
  attr_reader :slots, :steps
  attr_accessor :egg_generated
  def initialize
    @slots = [Slot.new(nil,100), Slot.new(nil,200)]
    @steps = 0
  end
  def count; slots.count(&:filled?); end
  def reset_egg_counters; self.egg_generated = false; end
  def update_on_step_taken; @steps += 1; end
  def generate_egg; PartyMon.new("Egg"); end
end
def _INTL(message, *args)
  args.each_with_index { |value, i| message = message.gsub("{#{i + 1}}", value.to_s) }
  message
end
def pbMessage(message, options = nil, _cancel = nil)
  $messages << message
  return nil unless options
  hook, $menu_hook = $menu_hook, nil
  hook.call if hook
  0
end
def pbConfirmMessage(message)
  $messages << message
  true
end
def check(description)
  raise description unless yield
end
require ARGV.fetch(0)
$flags = {"ilex_passed" => "false", "ilex_authored_tree_cut" => true}
$messages = []
first, other, extra = %w[First Other Extra].map { |n| PartyMon.new(n) }
$player = Player.new([first, other], 200)
$PokemonGlobal = Object.new
legacy = DayCare.new
$PokemonGlobal.instance_variable_set(:@day_care, legacy)
$game_map = Struct.new(:map_id).new(634)
check("False-string Ilex flag opened a service") { !BlueJohtoDayCare.explain(634) }
$flags["ilex_passed"] = true
daycare = BlueJohtoDayCare.facility(true)
check("Existing DayCare replaced") { !daycare.equal?(legacy) }
$menu_hook = proc { $player.party[0] = extra }
check("Deposit inserted a changed menu selection") do
  !BlueJohtoDayCare.deposit(daycare) && daycare.count == 0 && $player.party == [extra, other]
end
$player.party[0] = first
check("Original deposit identity changed or party was not updated") do
  BlueJohtoDayCare.deposit(daycare) && daycare.slots[0].pokemon.equal?(first) && $player.party == [other]
end
$flags["ilex_authored_tree_cut"] = 1
BlueJohtoDayCare.on_step
check("Invalid tree flag accrued native EXP steps") { daycare.steps.zero? && !BlueJohtoDayCare.explain(634) }
$flags["ilex_authored_tree_cut"] = true
BlueJohtoDayCare.on_step
$menu_hook = proc { daycare.slots[0].pokemon = extra }
check("Withdrawal released a different entity or charged") do
  !BlueJohtoDayCare.withdraw(daycare) && $player.money == 200 && daycare.slots[0].pokemon.equal?(extra)
end
daycare.slots[0].pokemon = first
$menu_hook = proc { daycare.slots[0].cost = 150 }
check("Withdrawal used a new price without reselecting") do
  !BlueJohtoDayCare.withdraw(daycare) && $player.money == 200 && daycare.slots[0].pokemon.equal?(first)
end
daycare.slots[0].cost = 100
check("Same Pokémon/reviewed price not delivered, or charged twice") do
  BlueJohtoDayCare.withdraw(daycare) && $player.money == 100 && daycare.count == 0 &&
    $player.party.last.equal?(first) && $messages.include?("Buscar First por 100?")
end
daycare.slots[0].pokemon, daycare.slots[1].pokemon = other, extra
daycare.egg_generated = true
$player.party.concat(4.times.map { PartyMon.new("Filler") })
check("Full party let egg mutate state") do
  !BlueJohtoDayCare.egg(daycare) && daycare.egg_generated == true && $player.party.size == 6
end
$player.party.pop
check("Egg pickup did not keep both deposited Pokémon") do
  BlueJohtoDayCare.egg(daycare) && !daycare.egg_generated &&
    $player.party.last.name == "Egg" && daycare.count == 2 && legacy.count == 0 && daycare.steps == 1
end
puts "JOHTO_J08_DAYCARE_SCOPE_IDENTITY_AND_PRICE_OK"
