# Isolated pinned interpreter exercise. No story flags, no native map and no file save.
old = File.binread(File.join(__dir__, "unova_bw1_xtr_receive_offline.rb"))
marker = "\n$notices = []\n$bitmap_probes = []\n"
raise "prior offline fixture seam changed" unless old.scan(marker).size == 1
eval(old.split(marker).first, TOPLEVEL_BINDING, "offline-stock-methods.rb", 1)
require_relative "unova_bw1_mom_hardened_qa"
class Interpreter
  def end_follower_overrides; end
end
module BlueRegions
  def self.snapshot; $fixture_region; end
end
graft(Object, "messages", [], [:pbMapInterpreter], :DEFN)
graft(Interpreter, "interpreter", [:Interpreter], [:clear, :setup, :get_self, :get_character,
                                                   :running?, :execute_script], :DEFN)
graft(Interpreter, "interpreter_commands", [:Interpreter], [:command_355], :DEFN)
graft(PokemonBag, "bag", [:PokemonBag], [:can_add?], :DEFN)
graft(ItemStorageHelper, "storage", [:ItemStorageHelper], [:can_add?], :DEFS)

# Keep stock eval's failure path loud rather than using the game UI or logging into a save.
def pbGetExceptionMessage(error)
  raise error
end

World = Struct.new(:map_id,:events)
Actor = Struct.new(:id,:map_id,:x,:y,:trigger,:list)
Cmd = Struct.new(:code,:parameters)
SystemContext = Struct.new(:map_interpreter)
Mom = BlueUnovaMomHardenedQA
$notices = []
$fixture_region = {"initial"=>"UNOVA","current"=>"UNOVA"}
$PokemonSystem = RUN.new(1)
$player = PLAYER.new(false)
$game_map = World.new(Mom::MAP,{})
$game_player = COORD.new(*Mom::APPROACH)
$game_system = SystemContext.new(Interpreter.allocate)
actor = Actor.new(Mom::SLOT,Mom::MAP,*Mom::ACTOR,0,[Cmd.new(355,[Mom::COMMAND]),Cmd.new(0,[])])
$game_map.events[Mom::SLOT] = actor
interp = pbMapInterpreter

def check_no_receipt
  check(!progress.key?(Mom::DONE) && $notices.empty? && !progress.key?(N_KEY) &&
        CHAIN.none? { |k| progress.key?(k) }, "a false receipt or seeded story flag slipped through")
end

def enter_action(list=nil,id=Mom::SLOT,map=Mom::MAP)
  target = $game_map.events.fetch(Mom::SLOT)
  runner = pbMapInterpreter
  lookup = list || target.list
  runner.setup(lookup,id,map)
  check(runner.command_355 == true, "engine command itself failed")
  # command_355 always returns true for a completed evaluation, independent of receipt.
end

case INPUT.fetch("mode")
when "hardened"
  $bag = PokemonBag.new
  $PokemonGlobal = Object.new
  $PokemonGlobal.instance_variable_set(:@blue_unova_bw1_prologue,{"QA_UNRELATED"=>"unchanged"})
  check(!Mom.handover, "direct call without running interpreter")
  interp.setup(actor.list,Mom::SLOT,Mom::MAP)
  check(!Mom.handover,"direct call sneaked through a selected page")
  enter_action(actor.list,0)
  enter_action(actor.list,2)
  enter_action(actor.list,Mom::SLOT,4000)
  enter_action(actor.list.map(&:dup))
  $fixture_region["initial"]="KANTO"
  enter_action
  $fixture_region["initial"]="UNOVA"
  $fixture_region["current"]="KANTO"
  enter_action
  $fixture_region["current"]="UNOVA"
  $game_player.direction=2
  enter_action
  $game_player.direction=8
  $game_player.x=10
  enter_action
  $game_player.x=11
  actor.trigger=1
  enter_action
  actor.trigger=0
  actor.y=6
  enter_action
  actor.y=7
  actor.list << Cmd.new(0,[])
  enter_action
  actor.list.pop
  check_no_receipt
  check($bag.add(Mom::ITEM,1) && $bag.quantity(Mom::ITEM)==1,"pre-owned scenario setup failed")
  enter_action
  check_no_receipt
  check($bag.quantity(Mom::ITEM)==1 && $bag.remove(Mom::ITEM,1),"pre-owned item was altered")
  check($bag.add(:TOWNMAP,1),"unable to occupy the real test pocket")
  enter_action
  check_no_receipt
  check($bag.quantity(Mom::ITEM)==0 && $bag.remove(:TOWNMAP,1), "full-bag state changed")
  fault = PokemonBag.new
  def fault.add(item,qty); false; end
  original = $bag
  $bag = fault
  check($bag.can_add?(Mom::ITEM,1),"fault scenario must pass preflight")
  enter_action
  check_no_receipt
  check($bag.quantity(Mom::ITEM)==0,"forced unsuccessful add changed capacity or progress")
  $bag = original
  enter_action
  check(progress=={"QA_UNRELATED"=>"unchanged",Mom::DONE=>true} && $bag.quantity(Mom::ITEM)==1 &&
        $notices==["Você recebeu o Xtransceiver."],"successful add did not commit exactly once")
  enter_action
  check($notices.size==1 && $bag.quantity(Mom::ITEM)==1,"repeated Action reissued item")
  puts JSON.generate({"hardened_action":true, "false_identity_cases":13,"preowned_refused":true,
       "full_bag_and_failed_add_without_narration":true,"retry_and_duplicate":true,"no_story_flags_seeded":true,
       "memory_witness": Base64.strict_encode64(Marshal.dump([$bag,$PokemonGlobal]))})
when "hardened_relaunch"
  # Only the runner's immediate freshly made process supplies these memory bytes.
  $bag,$PokemonGlobal = Marshal.load(Base64.strict_decode64(INPUT.fetch("witness")))
  before = progress.dup
  enter_action
  check($bag.quantity(Mom::ITEM)==1 && before=={"QA_UNRELATED"=>"unchanged",Mom::DONE=>true} &&
        before==progress && $notices.empty?,"isolated relaunch duplicated or lost the receipt")
  $game_map.map_id=4047
  $game_player.x,$game_player.y=[18,31]
  check(!BlueUnovaRoute2Shoes.play && !$player.has_running_shoes && $PokemonSystem.runstyle==1 &&
        progress==before && !progress.key?(N_KEY),"Mom receipt incorrectly bypassed actual N gate")
  puts JSON.generate({"restored_one_gift":true,"duplicate_silent":true,"shoes_need_real_n_flag":true})
else
  raise "unexpected Mom Action fixture phase"
end
