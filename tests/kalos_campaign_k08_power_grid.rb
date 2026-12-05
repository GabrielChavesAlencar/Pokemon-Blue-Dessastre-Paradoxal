# Source workflow; battle engine, contacts, rewards and map are in-memory fixtures.
require "tmpdir"
require "fileutils"
ROOT=File.expand_path("..",__dir__)
class PokemonGlobalMetadata
  attr_accessor :blue_regions
end
require_relative "../scripts/regions/KalosOpeningStory"
module BlueKalosCoumarineGym
  # Prior PLANT and Ramos proved at the preceding gate, not rerun in this fixture.
  def self.plant_open?; !!BlueKalosOpening.regional_state; end
  def self.flags; BlueKalosOpening.flags; end
end
%w[KalosPowerPlant KalosPowerGenerator KalosLumioseNorth KalosPrismTower].each do |name|
  require_relative "../scripts/regions/#{name}"
end
class Mon
  def egg?; false; end
  def fainted?; false; end
end
Actor=Struct.new(:event,:x,:y) do
  def pbFacingEvent(_); event; end
end
Event=Struct.new(:id,:name,:map_id,:x,:y,:list)
Command=Struct.new(:code,:parameters)
Temp=Struct.new(:battle_rules) do
  def clear_battle_rules; battle_rules.clear; end
end
module TrainerBattle
  def self.start_core(*args)
    $dispatched << args
    hook,$on_battle=$on_battle,nil
    hook.call if hook
    $game_temp.battle_rules.clear
    $result
  end
end
module BattleCreationHelperMethods
  def self.skip_battle?; $skip; end
end
module GameData
  class Item
    def self.try_get(id); Struct.new(:id,:portion_name_plural).new(id,"Full Restores") if id==:FULLRESTORE; end
  end
end
Bag=Struct.new(:items) do
  def quantity(item); items.fetch(item,0); end
  def add_all(item,q)
    $attempts << [item,q]
    return false unless $space
    items[item]=quantity(item)+q
    hook,$on_reward=$on_reward,nil
    hook.call if hook
    true
  end
end
def _INTL(text,*); text; end
def pbMessage(*); nil; end
def pbConfirmMessage(*)
  hook,$on_confirm=$on_confirm,nil
  hook.call if hook
  $confirm
end
def setBattleRule(*args)
  raise "foreign rule replaced" unless $game_temp.battle_rules.empty?
  $game_temp.battle_rules[:fixture]=args
end
def check(ok,label); raise label unless ok; end
def fixture_error
  yield
  raise "expected fixture"
rescue RuntimeError => e
  raise unless e.message=="battle error"
end
gen=BlueKalosPowerGenerator
plant=BlueKalosPowerPlant
city=BlueKalosLumioseNorth
prism=BlueKalosPrismTower
author=File.read(File.join(ROOT,"scripts/regions/kalos_power_generator.py"))
check(author.scan('(2703, (13, 6), "KALOS_POWER_GRID_CONTROL", "restore_grid")').length==1,
      "author's console binding differs")
gen::COMMAND_CONTACTS.each do |key,(id,name,x,y)|
  check(author.scan("(#{id}, (#{x}, #{y}), \"#{name}\", \"battle(:#{key})\")").length==1,
        "authored command-room trainer binding differs")
end
Dir.mktmpdir("kalos-k08-grid-source") do |fixture|
  Dir.chdir(fixture) do
    $PokemonGlobal=PokemonGlobalMetadata.new
    state=$PokemonGlobal.blue_regions={"version"=>1,"current"=>"KALOS"}
    local=BlueKalosOpening.flags
    plant::TRAINERS.each_value { |_,_,key| local[key]=true }
    local[plant::PASS]=true
    $player=Struct.new(:party,:badges).new([Mon.new],Array.new(8,true))
    # Existing command-room reservation; this still writes no map or game data.
    page=[Command.new(355,["BlueKalosPowerGenerator.restore_grid"]),Command.new(0,[])]
    console=Event.new(2703,"KALOS_POWER_GRID_CONTROL",5156,13,6,page)
    command_events=gen::COMMAND_CONTACTS.to_h do |key,(id,name,x,y)|
      actions=[Command.new(355,["BlueKalosPowerGenerator.battle(:#{key})"]),Command.new(0,[])]
      [key,Event.new(id,name,5156,x,y,actions)]
    end
    admin,aliana=command_events.values_at(:admin,:aliana)
    events=[console,admin,aliana].to_h { |event| [event.id,event] }
    $game_map=Struct.new(:map_id,:events).new(5156,events)
    $game_player=Actor.new(console,13,7)
    $game_temp=Temp.new({})
    $bag=Bag.new({}); $attempts=[]; $dispatched=[]
    $result=1; $skip=false; $confirm=true; $space=false
    $on_battle=nil; $on_reward=nil; $on_confirm=nil
    FileUtils.mkdir_p("Data")
    File.write(plant::READY_FILE,plant::READY_VALUE)
    File.write(city::READY_FILE,city::READY_VALUE)
    File.write(prism::READY_FILE,prism::READY_VALUE)
    check(!gen.generator_open? && !gen.battle(:one),"unready generator allowed combat")
    File.write(gen::READY_FILE,gen::READY_VALUE)
    check(gen.generator_open? && !gen.command_open? && !gen.restore_grid && !city.north_open?,
          "command or grid bypassed gallery")
    $skip=true
    check(!gen.battle(:one) && $dispatched.empty?, "skip launched native call")
    $skip=false
    $on_battle=-> { $game_temp.battle_rules.replace(external:"keep"); raise "battle error" }
    fixture_error { gen.battle(:one) }
    check($game_temp.battle_rules=={external:"keep"} && !gen.won?(local,:one),
          "foreign shared object rules erased or defeat credited")
    $game_temp.battle_rules.clear
    old_temp=$game_temp
    $on_battle=-> { $game_temp=Temp.new({external:"other temp"}); raise "battle error" }
    fixture_error { gen.battle(:one) }
    check($game_temp.battle_rules=={external:"other temp"} && !gen.won?(local,:one),
          "rules on replacement context overwritten")
    $game_temp=old_temp; old_temp.battle_rules.clear
    $on_battle=-> { raise "battle error" }
    fixture_error { gen.battle(:one) }
    check($game_temp.battle_rules.empty? && !gen.won?(local,:one), "our own rules survived failure")
    actor=$game_player
    $on_battle=-> { $game_player=actor.dup }
    check(!gen.battle(:one) && !gen.won?(local,:one), "changed actor kept result")
    $game_player=actor
    previous=$dispatched.length
    gen::WING.each_with_index do |key,i|
      check(!gen.command_open? && !gen.battle(:admin) && !gen.battle(:aliana) && !gen.restore_grid &&
            !city.north_open?, "opened command with only #{i} confirmed fights")
      check(gen.battle(key) && gen.won?(local,key) && !gen.battle(key) &&
            $dispatched.length==previous+i+1, "gallery win absent or repeated")
      check($dispatched.last==gen::TRAINERS[key][0,3], "wrong gallery variant")
    end
    before_command=$dispatched.length
    check(gen.command_open? && !gen.combat_complete? && !gen.battle(:admin) && !gen.battle(:aliana) &&
          $dispatched.length==before_command && !gen.restore_grid && !prism.entry_open?,
          "console contact dispatched a command trainer")
    $game_player.event=aliana
    check(!gen.battle(:aliana) && $dispatched.length==before_command,"physical Aliana bypassed admin")
    $game_player.event=admin
    roster_page=admin.list
    admin.list=aliana.list
    check(!gen.battle(:admin) && $dispatched.length==before_command,"different event script reached Admin")
    admin.list=roster_page
    admin.map_id=$game_map.map_id=5153 # Existing Prism Arena, never command-room authority.
    check(!gen.battle(:admin) && $dispatched.length==before_command,"foreign room launched an exact command page")
    admin.map_id=$game_map.map_id=5156
    check(gen.battle(:admin) && !gen.battle(:admin) && !gen.combat_complete? &&
          $dispatched.last==gen::TRAINERS[:admin][0,3],"wrong admin or unguarded followup")
    $game_player.event=aliana
    $result=2
    check(!gen.battle(:aliana) && !gen.won?(local,:aliana) &&
          !gen.restore_grid && !city.north_open? && !prism.entry_open?, "loss powered Lumiose")
    $result=1
    $on_battle=-> { $game_player.event=events[aliana.id]=aliana.dup }
    check(!gen.battle(:aliana) && !gen.won?(local,:aliana), "replacement live Aliana received credit")
    $game_player.event=events[aliana.id]=aliana
    $on_battle=-> { local.delete(gen::TRAINERS[:admin][3]) }
    check(!gen.battle(:aliana) && !gen.won?(local,:aliana), "replaced prior admin result granted Aliana")
    $game_player.event=admin
    check(gen.battle(:admin),"original Admin retry lost")
    $game_player.event=aliana
    check(gen.battle(:aliana) && !gen.battle(:aliana) && gen.combat_complete? &&
          !gen.power_online? && !city.north_open? && !prism.entry_open? &&
          !gen.restore_grid,"ordered victory, console and city gates not independent")
    $game_player.event=console.dup
    check(!gen.restore_grid && !city.north_open?,"copy of console powered city")
    $game_player.event=console
    $confirm=false
    check(!gen.restore_grid && !city.north_open?,"cancel powered city")
    $confirm=true
    $on_confirm=-> { $game_player.event=nil }
    check(!gen.restore_grid && !city.north_open?,"stale console context powered city")
    $game_player.event=console
    check(gen.restore_grid && gen.power_online? && city.north_open? && prism.entry_open? &&
          local[gen::GRID]==gen::TRANSMITTING && !local.key?(gen::MASKED_REWARD) &&
          $bag.quantity(:FULLRESTORE)==0,"activation or full bag retry failed")
    $space=true
    $on_reward=-> { check(!gen.restore_grid,"reward UI nested callback duplicated") }
    check(gen.restore_grid && !gen.restore_grid && gen.power_online? &&
          local[gen::MASKED_VISIT]==true && local[gen::MASKED_REWARD]==true &&
          $bag.quantity(:FULLRESTORE)==2 && $attempts==[[:FULLRESTORE,2],[:FULLRESTORE,2]],
          "reward did not retry once or grid duplicated")
    aliana_result=gen::TRAINERS[:aliana][3]
    local.delete(aliana_result)
    check(local[gen::GRID]==gen::TRANSMITTING && !city.north_open? && !prism.entry_open?,
          "unbacked transmission marker opened North or Prism")
    local[aliana_result]=true # Restore the previous modeled source win before changing region.
    state["current"]="HOENN"
    check(!city.north_open? && !prism.entry_open? && !gen.power_online?,"grid unlocked a foreign context")
  end
end
puts "KALOS_K08_SOURCE_POWER_GRID_OK gallery=6 admin_before_aliana=true command_bound=2 foreign_rules=preserved console=2703:13,6 fullrestore=2_once north_and_prism=after_grid"
