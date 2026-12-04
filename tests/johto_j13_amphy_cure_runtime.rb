# Inert native-pocket model and authored actor fixtures. No real map/save or engine.
module BlueJohtoPilot
  def self.regional_state; $record if $record["current"] == "JOHTO"; end
  def self.progress; $flags; end
end
module BlueJohtoCoastalReturn
  def self.physical_returned?; $mode == :surf; end
  def self.fly_returned?; $mode == :fly; end
end
module GameData
  module Item
    def self.try_get(item)
      return nil unless item == :SECRETPOTION
      Struct.new(:pocket, :is_key_item?, :price, :field_use, :battle_use).new(1,true,0,0,0)
    end
  end
end
class Bag
  attr_reader :pockets, :removals
  def initialize
    @pockets = {1=>[[:OTHERKEY,1],nil], 2=>[[:POTION,3]]}
    @removals = 0
  end
  def quantity(item)
    row = pockets[1].compact.find { |entry| entry[0] == item }
    row ? row[1] : 0
  end
  def has?(item); quantity(item) > 0; end
  def remove(item, amount)
    @removals += 1
    rows = pockets[1]
    row = rows.compact.find { |entry| entry[0] == item }
    return false unless row && row[1] >= amount
    row[1] -= amount
    rows.delete(row) if row[1] == 0
    $remove_hook.call if $remove_hook
    !$partial_failure
  end
end
Actor = Struct.new(:name,:refreshes) do
  def refresh; self.refreshes += 1; end
end
def _INTL(s,*); s; end
def pbMessage(*); end
def pbConfirmMessage(*)
  hook, $confirm_hook = $confirm_hook, nil
  hook.call if hook
  !$declined
end
def pbReceiveItem(item,n)
  $bag.pockets[1] << [item,n]
  true
end
def check(reason)
  raise reason unless yield
end
ARGV.each { |p| require p }
[:surf,:fly].each do |mode|
  $record = {"current"=>"JOHTO"}
  $flags = {}
  $mode = nil
  $bag = Bag.new
  patient = Actor.new(BlueJohtoAmphyCure::PATIENT,0)
  wrong = Actor.new("JH_OTHER",0)
  $game_map = Struct.new(:map_id,:events).new(990,{1=>patient,2=>wrong})
  $game_self_switches = {}
  check("Cure callback failed to establish the lighthouse request") do
    BlueJohtoAmphyCure.jasmine(990,1) && BlueJohtoOlivineLighthouse.requested? && $bag.removals == 0
  end
  $game_map.map_id = 991
  check("Pharmacist did not grant the one prescription") do
    BlueJohtoCianwoodPharmacy.dispense(991) && $bag.quantity(:SECRETPOTION) == 1
  end
  $game_map.map_id = 990
  check("No return proof consumed the medicine") do
    BlueJohtoAmphyCure.jasmine(990,1) && !BlueJohtoAmphyCure.healed? && $bag.removals == 0
  end
  $mode = mode
  check("Wrong or missing patient could consume medicine") do
    !BlueJohtoAmphyCure.jasmine(990,2) && !BlueJohtoAmphyCure.jasmine(990,3) &&
      $bag.removals == 0 && $game_self_switches.empty?
  end
  $confirm_hook = proc { $game_map.events[1] = patient.dup }
  check("Changed actor with same name consumed medicine") do
    !BlueJohtoAmphyCure.jasmine(990,1) && $bag.removals == 0 && !BlueJohtoAmphyCure.healed?
  end
  $game_map.events[1] = patient
  $declined = true
  check("Decline consumed a dose") { !BlueJohtoAmphyCure.jasmine(990,1) && $bag.removals == 0 }
  $declined = false
  before = Marshal.dump($bag.pockets)
  $partial_failure = true
  check("Partial native removal not rolled back byte-equal") do
    !BlueJohtoAmphyCure.jasmine(990,1) && Marshal.dump($bag.pockets) == before &&
      !BlueJohtoAmphyCure.healed?
  end
  $partial_failure = false
  $remove_hook = proc { $game_map.events[1] = patient.dup }
  check("Actor drift during inventory commit spent medicine") do
    !BlueJohtoAmphyCure.jasmine(990,1) && Marshal.dump($bag.pockets) == before &&
      !BlueJohtoAmphyCure.healed? && $game_self_switches.empty?
  end
  $remove_hook = nil
  $game_map.events[1] = patient
  check("Valid cure didn't commit dose and owned display") do
    BlueJohtoAmphyCure.jasmine(990,1) && $bag.quantity(:SECRETPOTION) == 0 &&
      $flags[BlueJohtoAmphyCure::LEDGER] == {"completed"=>true,"dose"=>1,"return"=>mode.to_s} &&
      $game_self_switches == {[990,1,"A"]=>true} && patient.refreshes == 1 &&
      $bag.pockets == {1=>[[:OTHERKEY,1],nil], 2=>[[:POTION,3]]}
  end
  attempts = $bag.removals
  $flags = Marshal.load(Marshal.dump($flags))
  $game_self_switches = {}
  check("Reload failed to repair display or changed the wrong actor") do
    !BlueJohtoAmphyCure.sync_display(990,2) && BlueJohtoAmphyCure.amphy(990,1) &&
      BlueJohtoAmphyCure.jasmine(990,1) && $bag.removals == attempts &&
      $game_self_switches == {[990,1,"A"]=>true} && wrong.refreshes.zero? && patient.refreshes == 2
  end
end
puts "JOHTO_J13_AMPHY_OWNED_SINGLE_DOSE_RECONCILE_SOURCE_ONLY"
