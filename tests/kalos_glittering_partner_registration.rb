# Source contract only; native battle outcomes are still checked under Game.exe.
require_relative "../scripts/regions/KalosGlittering"

class Pokemon; end
class TestGlobal
  attr_accessor :partner,:bicycle,:surfing,:diving
end
class TestTemp
  attr_reader :battle_rules
  def initialize; @battle_rules={}; end
  def clear_battle_rules; @battle_rules.clear; end
end
Player=Struct.new(:female?)
module GameData
  class Trainer
    def self.exists?(*args)
      [
        [:BLUE_KALOS_GLITTERING_SE,"Serena",0],
        [:BLUE_KALOS_GLITTERING_CA,"Calem",0],
        [:BLUE_KALOS_GLITTERING_FLARE,"Recruta",3],
        [:BLUE_KALOS_GLITTERING_FLARE_F,"Recruta",4]
      ].include?(args)
    end
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; false; end
end
class TrainerBattle
  def self.start_core(*args)
    $calls<<[:battle,args]
    raise "battle didn't receive intended native rules" unless $game_temp.battle_rules["exact"]==
      ["double","canlose","cannotrun","outcome",-1]
    raise "missing native partner" unless $PokemonGlobal.partner.equal?($candidate)
    raise "native battle failed" if $mode==:battle_failure
    $game_temp.clear_battle_rules
    case $mode
    when :replaced
      $PokemonGlobal.partner=$replacement
    when :global_replaced
      $PokemonGlobal=$replacement_global
    when :loss
      return 2
    end
    1
  end
end

def check(condition, message)
  raise message unless condition
end

def _INTL(message,*); message; end

def pbRegisterPartner(*args)
  $calls<<[:register,args]
  $PokemonGlobal.partner=$candidate
  if $mode==:register_failure
    raise "native register failed after assignment"
  end
  nil # result is not evidence of the native state write
end

def pbDeregisterPartner
  $calls << [:deregister]
  $PokemonGlobal.partner=nil
end

def setBattleRule(*rules)
  $game_temp.battle_rules["exact"]=rules
end

runtime=BlueKalosGlittering
def runtime.ready?; true; end
def runtime.flags; $flags; end
def runtime.pair_event_here?(map,actor); map.equal?($game_map) && actor.equal?($game_player); end
def runtime.pbConfirmMessage(*); $mode!=:decline; end
def runtime.pbMessage(*); nil; end

def prepare(mode, female=false)
  $mode,$calls=mode,[]
  $PokemonGlobal=TestGlobal.new
  $game_temp=TestTemp.new
  $player=Player.new(female)
  $game_map,$game_player=Object.new,Object.new
  $flags={"starter"=>"CHESPIN","glittering_flare_entrance"=>true,"glittering_flare_lower"=>true}
  mons=[Pokemon.new,Pokemon.new,Pokemon.new]
  $candidate=[female ? :BLUE_KALOS_GLITTERING_CA : :BLUE_KALOS_GLITTERING_SE,
    female ? "Calem" : "Serena",2_247_013_908,mons]
end

def rejected_and_clean(runtime)
  check(!runtime.pair_battle($flags),"wrong registration started battle")
  check($PokemonGlobal.partner.nil? && $calls.map(&:first)==[:register,:deregister],
    "malformed owned registration leaked or started battle")
  check($game_temp.battle_rules.empty? && !$flags.key?(runtime::PAIR_WIN),"malformed registration changed progress")
end

prepare(:ok)
check(runtime.pair_battle($flags),"four-field Essentials contract rejected")
check($PokemonGlobal.partner.nil? && $calls.map(&:first)==[:register,:battle,:deregister],
  "owned Essentials partner not cleaned")
check($flags[runtime::NATIVE_ALLY_WIN]=="Serena:0","using random instance ID instead of PBS version")
check($calls.first[1]==[:BLUE_KALOS_GLITTERING_SE,"Serena",0],"wrong authored Serena profile")

prepare(:ok,true)
$candidate[2]=0xFB1EA8D9
$candidate[3].reverse!
$candidate<<[:POTION]
check(runtime.pair_battle($flags),"DBK five-field layout or reordered party rejected")
check($PokemonGlobal.partner.nil? && $calls.map(&:first)==[:register,:battle,:deregister],
  "owned DBK partner not cleaned")
check($flags[runtime::NATIVE_ALLY_WIN]=="Calem:0","wrong Calem receipt")

[
  ->(row) { row[0]=:ACE_TRAINER },
  ->(row) { row[1]="Calem" },
  ->(row) { row[2]="wrong native ID type" },
  ->(row) { row[3]=[] },
  ->(row) { row[3]<<Object.new },
  ->(row) { row<<:POTION },
  ->(row) { row.concat([[],{}]) }
].each do |mutate|
  prepare(:malformed)
  mutate.call($candidate)
  rejected_and_clean(runtime)
end

prepare(:decline)
check(!runtime.pair_battle($flags) && $calls.empty? && $PokemonGlobal.partner.nil?,
  "decline attempted a registration")

prepare(:ok)
prior=[:OTHER,"Existing",1,[Pokemon.new],[]]
$PokemonGlobal.partner=prior
check(!runtime.pair_battle($flags) && $calls.empty? && $PokemonGlobal.partner.equal?(prior),
  "pre-existing partner changed")

[:register_failure,:battle_failure].each do |failure|
  prepare(failure)
  begin
    runtime.pair_battle($flags)
    raise "missing native #{failure} exception"
  rescue RuntimeError => e
    check(e.message.start_with?("native "),e.message)
  end
  check($PokemonGlobal.partner.nil? && $calls.last==[:deregister] && $game_temp.battle_rules.empty? &&
    !$flags.key?(runtime::PAIR_WIN),"native exception leaked partner/rules or granted victory")
end

prepare(:loss)
check(!runtime.pair_battle($flags) && $PokemonGlobal.partner.nil? && !$flags.key?(runtime::PAIR_WIN),
  "native loss granted progress or leaked partner")

prepare(:replaced)
# Same identity fields and party data are insufficient; only object identity
# identifies the registration that belongs to this dialogue.
$replacement=$candidate.dup
check(!runtime.pair_battle($flags) && $PokemonGlobal.partner.equal?($replacement) &&
  $calls.map(&:first)==[:register,:battle] && !$flags.key?(runtime::PAIR_WIN),
  "unrelated replacement was removed or awarded progress")

prepare(:global_replaced)
old_global=$PokemonGlobal
$replacement_global=TestGlobal.new
$replacement_global.partner=prior
check(!runtime.pair_battle($flags) && old_global.partner.nil? && $PokemonGlobal.equal?($replacement_global) &&
  $PokemonGlobal.partner.equal?(prior) && $calls.map(&:first)==[:register,:battle] &&
  !$flags.key?(runtime::PAIR_WIN),"restoration touched a different global profile")

puts "KALOS_GLITTERING_PARTNER_REGISTRATION_SOURCE_OK"
