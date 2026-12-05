# Structural tests only: use real callbacks, substitute only engine I/O.
require "json"
require_relative "../scripts/regions/KalosAmbrette"

ROOT=File.expand_path("..",__dir__)
PIN=JSON.parse(File.read(File.join(ROOT,"qa/kalos_campaign/k05_ambrette_mapid_slice.json")))
Lab=BlueKalosAmbrette
module BlueKalosConnecting
  def self.flags; $flags; end
end

module TestRegistry
  Entry=Struct.new(:name)
  def try_get(id); Entry.new(id.to_s); end
  alias get try_get
end
module GameData
  module Item; extend TestRegistry; end
  module Species; extend TestRegistry; end
end

Pokemon=Struct.new(:species,:level)
Player=Struct.new(:party) do
  def party_full?; party.length >= 6; end
end
Map=Struct.new(:map_id,:events)
Event=Struct.new(:id,:map_id,:name,:x,:y,:list)
Command=Struct.new(:code,:parameters)
Actor=Struct.new(:x,:y,:faced) do
  def pbFacingEvent(_); faced; end
end
class Bag
  attr_accessor :blocked
  def initialize; @counts=Hash.new(0); @blocked=false; end
  def quantity(id); @counts[id]; end
  def has?(id); quantity(id)>0; end
  def add(id,count)
    return false if blocked
    @counts[id]+=count
    true
  end
  def remove(id,count)
    return false if @counts[id]<count
    @counts[id]-=count
    true
  end
end

$checks=0
def check(value, explanation)
  raise explanation unless value
  $checks+=1
end

def _INTL(message,*); message; end
def pbMessage(_, opts=nil, *)
  return unless opts
  hook, $choice_hook=$choice_hook,nil
  hook.call if hook
  $selection
end
def pbConfirmMessage(_)
  hook, $confirm_hook=$confirm_hook,nil
  hook.call if hook
  $confirmed
end
def pbAddToPartySilent(pokemon)
  $native_grants+=1
  return false if $grant_mode==:skip
  raise "native party API test error" if $grant_mode==:error
  $player.party << pokemon
  raise "native error after grant" if $grant_mode==:after_write_error
  true
end

def reset(id=5070)
  _,num,name,x,y=Lab::LAB_RESTORE_CONTACT
  event=Event.new(num,id,name,x,y,[Command.new(355,["BlueKalosAmbrette.lab_restore"]),Command.new(0,[])])
  $game_map=Map.new(id,{num=>event})
  $game_player=Actor.new(x,y+1,event)
  $player=Player.new([Pokemon.new(:FROAKIE,5)])
  $bag=Bag.new
  $flags={}
  $grant_mode=:accept
  $confirmed=true
  $selection=0
  $choice_hook=$confirm_hook=nil
  $native_grants=0
end

map=PIN.fetch("map")
event=PIN.fetch("event")
generator=File.read(File.join(ROOT,"scripts/regions/kalos_ambrette.py"))
check(PIN["inventory_revision"].match?(/\A[0-9a-f]{40}\z/) && map["symbol"]=="LAB_FOSSEIS" &&
      map["key"]=="kalos:xy:lab_fosseis" && [map["width"],map["height"]]==[17,13] &&
      Lab::LAB_RESTORE_CONTACT == [map["id"],event["id"],event["name"],event["x"],event["y"]],
      "canonical MapID/event evidence drifted")
check(generator.include?('"LAB_FOSSEIS": ((701, (8, 4), "KALOS_FOSSIL_ASSISTANT", "lab_restore"),)') &&
      generator.include?('script=f"BlueKalosAmbrette.{callback}"'),
      "map generator no longer emits this callback as the authentic lab assistant")

Lab::FOSSILS.each do |fossil,species|
  reset
  initial=$player.party.first
  $bag.add(fossil,1)
  check(Lab.lab_restore, "legitimate lab restoration rejected")
  check($bag.quantity(fossil)==0 && $native_grants==1 && $player.party.size==2 &&
        $player.party[0].equal?(initial) && [$player.party.last.species,$player.party.last.level]==[species,20],
        "did not exchange one fossil for one species at Lv.20")
  check(!Lab.lab_restore && $native_grants==1 && $player.party.size==2 && $flags.empty?,
        "restoration ran twice without a second fossil or changed progress")
end

reset(917)
$bag.add(:SAILFOSSIL,1)
check(Lab.lab_restore && $player.party.last.species==:AMAURA, "old authored lab fixture no longer works")

[
  -> { $game_map.map_id=2001; $game_player.faced.map_id=2001 },
  -> { $game_map.map_id=5011; $game_player.faced.map_id=5011 },
  -> { $game_player.faced=$game_player.faced.dup },
  -> { $game_player.faced.list[0].parameters=["BlueKalosAmbrette.old_rod"] },
  -> { $game_player.faced.x+=1 },
].each do |invalid_context|
  reset
  $bag.add(:JAWFOSSIL,1)
  invalid_context.call
  check(!Lab.lab_restore && $bag.quantity(:JAWFOSSIL)==1 && $native_grants==0,
        "fossil consumed by unowned lab action")
end

[:choice_hook,:confirm_hook].each do |stage|
  [
    -> { $game_map=$game_map.dup },
    -> { $game_player.x+=1 },
    -> { $game_player.faced=$game_player.faced.dup },
    -> { $game_player.faced.list[0].parameters=["BlueKalosAmbrette.old_rod"] },
    -> { $player=$player.dup },
    -> { $player.party[0]=$player.party[0].dup },
    -> { $bag=Bag.new; $bag.add(:JAWFOSSIL,1) },
    -> { $flags=$flags.dup },
    -> { $bag.add(:JAWFOSSIL,1) },
  ].each do |edit|
    reset
    $bag.add(:JAWFOSSIL,1)
    original_bag=$bag
    hook=-> { edit.call }
    if stage==:choice_hook
      $choice_hook=hook
    else
      $confirm_hook=hook
    end
    check(!Lab.lab_restore && original_bag.quantity(:JAWFOSSIL)>=1 &&
          $bag.quantity(:JAWFOSSIL)>=1 && $native_grants==0,"stale #{stage} was allowed")
  end
end

reset
$bag.add(:JAWFOSSIL,1)
$bag.add(:SAILFOSSIL,1)
$selection=2
check(!Lab.lab_restore && $bag.quantity(:JAWFOSSIL)==1 && $bag.quantity(:SAILFOSSIL)==1,"cancel consumed")
$selection=1
$confirmed=false
check(!Lab.lab_restore && $bag.quantity(:SAILFOSSIL)==1,"decline consumed")
$confirmed=true
5.times { $player.party << Pokemon.new(:ZIGZAGOON,3) }
check(!Lab.lab_restore && $bag.quantity(:SAILFOSSIL)==1 && $native_grants==0,"full party consumed")

reset
$bag.add(:JAWFOSSIL,1)
$confirm_hook=-> { check(!Lab.lab_restore,"restore was reentrant") }
$grant_mode=:skip
check(!Lab.lab_restore && $bag.quantity(:JAWFOSSIL)==1 &&
      $player.party.length==1 && $flags.empty?,"failed native add lost the fossil")

$grant_mode=:error
begin
  Lab.lab_restore
  raise "expected native party API test error"
rescue RuntimeError => error
  raise unless error.message=="native party API test error"
end
check($bag.quantity(:JAWFOSSIL)==1 && $flags.empty?,"exception lost the fossil")
$grant_mode=:after_write_error
begin
  Lab.lab_restore
  raise "expected native error after grant"
rescue RuntimeError => error
  raise unless error.message=="native error after grant"
end
check($bag.quantity(:JAWFOSSIL)==0 && $player.party.length==2 && $flags.empty?,"error after grant duplicated the fossil")

reset
$bag.add(:SAILFOSSIL,1)
$bag.blocked=true
$grant_mode=:skip
check(!Lab.lab_restore && $flags[Lab::REFUND]=="SAILFOSSIL" &&
      !$bag.has?(:SAILFOSSIL) && $player.party.size==1,"blocked refund lost claim")
grants=$native_grants
check(!Lab.lab_restore && $flags[Lab::REFUND]=="SAILFOSSIL","blocked claim disappeared")
$bag.blocked=false
check(Lab.lab_restore && $bag.quantity(:SAILFOSSIL)==1 && $flags.empty? && $native_grants==grants,
      "refund retry created a Pokémon or gave more than one fossil")
$grant_mode=:accept
check(Lab.lab_restore && !$bag.has?(:SAILFOSSIL) && $player.party.last.species==:AMAURA,
      "refunded fossil could not be restored")

puts "KALOS_K05_AMBRETTE_RESTORE_CONTEXT_OK checks=#{$checks} transfer=one_fossil_one_level20 stale_context_denied=1 rollback=1 native_engine=0"
