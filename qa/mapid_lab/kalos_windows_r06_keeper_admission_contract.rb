# Source-only model; never loaded by game, installers, or mounted workflows.
require "json"
require "digest"
def assert(test, msg)
  abort("R06 source contract: " + msg) unless test
end
module BlueKalosOpening
  class << self
    attr_accessor :local
  end
  def self.flags; local; end
end
module BlueKalosPostViola
  class << self
    attr_accessor :open
  end
  def self.r04_open?; open == true; end
end
def _INTL(text); text; end
original=File.binread(ARGV.fetch(0))
expected=Digest::SHA1.hexdigest("blob #{original.bytesize}\0" + original)
assert(expected=="85f1dedce1adfc6a88ee8a5b76690b84cd0c6907","original provider blob diverged")
eval(original,TOPLEVEL_BINDING,"pinned-KalosCamphrier.rb")
class << BlueKalosCamphrier
  attr_accessor :messages,:on_message
  def pbMessage(text)
    messages << text
    on_message&.call
  end
end
B=BlueKalosCamphrier
Event=Struct.new(:id,:map_id,:name,:x,:y,:trigger)
Interpreter=Struct.new(:recipient,:active) do
  def get_character(key); key==0 ? recipient : nil; end
  def running?; active; end
end
World=Struct.new(:map_id,:events)
Hero=Struct.new(:facing) do
  def pbFacingEvent(stepped); stepped ? facing : nil; end
end
SystemState=Struct.new(:map_interpreter)

def reset_world
  BlueKalosOpening.local = {"sycamore_won"=>true, "sycamore_partner"=>"BULBASAUR"}
  BlueKalosPostViola.open = true
  e=Event.new(401,5139,"KALOS_SHABBONEAU_KEEPER",9,4,0)
  $game_map=World.new(5139,{401=>e})
  $game_player=Hero.new(e)
  $game_system=SystemState.new(Interpreter.new(e,true))
  B.messages=[]
  B.on_message=nil
end

# Prove why a new contract is meaningful: the unchanged provider accepts an
# out-of-context invocation after otherwise-valid prior milestones.
reset_world
$game_map.map_id=5022
assert(B.keeper && B.r06_open?, "baseline no longer exhibits missing actor context")

# Proposed exact-source splice. A future owned compiler stage may bind this
# only to the corresponding native interpreter; this test never mounts it.
replacement=<<~'RUBY_METHOD'
  def self.keeper_context?(local)
    return false unless local && flags.equal?(local) && r05_open?
    map, hero, system = $game_map, $game_player, $game_system
    return false unless map && map.map_id == 5139 && hero && system
    keeper=map.events[401] if map.events.is_a?(Hash)
    return false unless keeper && [keeper.id, keeper.map_id, keeper.name, keeper.x, keeper.y, keeper.trigger] ==
      [401, 5139, "KALOS_SHABBONEAU_KEEPER", 9, 4, 0]
    interpreter=system.map_interpreter if system.respond_to?(:map_interpreter)
    !!(interpreter && interpreter.running? && interpreter.respond_to?(:get_character,true) &&
       interpreter.__send__(:get_character,0).equal?(keeper) &&
       hero.pbFacingEvent(true).equal?(keeper))
  end

  def self.keeper
    local=flags
    return false unless keeper_context?(local)
    map, hero, interpreter, owner=$game_map, $game_player, $game_system.map_interpreter, $game_map.events[401]
    loan=local["palace_flute_loan"] == true
    if loan
      pbMessage(_INTL("Guardião: Você encontrou a Flauta Poké. Guarde-a para quando a ponte puder ser reaberta."))
    else
      pbMessage(_INTL("Guardião: A flauta que acorda Snorlax está no Palácio Parfum. Pegue o desvio pela Rota 6."))
    end
    return false unless keeper_context?(local) && $game_map.equal?(map) &&
      $game_player.equal?(hero) && $game_system.map_interpreter.equal?(interpreter) &&
      $game_map.events[401].equal?(owner)
    local["shabboneau_briefed"]=true unless loan
    true
  end
RUBY_METHOD
anchor=/  def self\.keeper\n.*?(?=  def self\.r06_open\?\n)/m
assert(original.scan(anchor).length==1,"keeper splice ambiguous")
eval("module BlueKalosCamphrier\n" + replacement + "end\n", TOPLEVEL_BINDING,"source-only-keeper.rb")

controls={
  wrong_map: -> { $game_map.map_id=5022 },
  wrong_index: -> { $game_map.events[401].id=402 },
  wrong_event_map: -> { $game_map.events[401].map_id=5022 },
  wrong_name: -> { $game_map.events[401].name="KALOS_CASTLE_GUIDE" },
  wrong_tile: -> { $game_map.events[401].x=8 },
  wrong_trigger: -> { $game_map.events[401].trigger=1 },
  wrong_interpreter_event: -> { $game_system.map_interpreter.recipient=$game_map.events[401].dup },
  idle_interpreter: -> { $game_system.map_interpreter.active=false },
  no_facing: -> { $game_player.facing=nil },
  wrong_facing_identity: -> { $game_player.facing=$game_map.events[401].dup },
  missing_victory: -> { BlueKalosOpening.local.delete("sycamore_won") },
  missing_partner: -> { BlueKalosOpening.local.delete("sycamore_partner") },
  wrong_partner: -> { BlueKalosOpening.local["sycamore_partner"]="FENNEKIN" },
  missing_r04: -> { BlueKalosPostViola.open=false }
}
controls.each do |label,setup|
  reset_world
  setup.call
  before=Marshal.dump(BlueKalosOpening.local)
  assert(!B.keeper && !B.r06_open? && B.messages.empty? && Marshal.dump(BlueKalosOpening.local)==before,
         "wrong context admitted: #{label}")
end

reset_world
B.on_message=-> { $game_system.map_interpreter=Interpreter.new($game_map.events[401],true) }
before=Marshal.dump(BlueKalosOpening.local)
assert(!B.keeper && !B.r06_open? && B.messages.length==1 && Marshal.dump(BlueKalosOpening.local)==before,
       "interpreter changed during dialogue")

reset_world
assert(!B.r06_open? && B.keeper && B.r06_open? && B.messages.length==1 &&
  BlueKalosOpening.local=={"sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","shabboneau_briefed"=>true},
  "authentic context fixture did not yield exactly one briefing and no item")
before=Marshal.dump(BlueKalosOpening.local)
assert(B.keeper && B.r06_open? && Marshal.dump(BlueKalosOpening.local)==before,
  "repeat changed prior milestone")

reset_world
BlueKalosOpening.local["palace_flute_loan"]=true
before=Marshal.dump(BlueKalosOpening.local)
assert(B.keeper && !B.r06_open? && Marshal.dump(BlueKalosOpening.local)==before,
  "loan branch backfilled briefing")

puts "MAPID_WINDOWS_KALOS_R06_KEEPER_SOURCE_ADMISSION_OK " + JSON.generate(
  map:5139,event:401,position:[9,4],action:0,negative_controls:controls.size+1,
  baseline_context_gap:true,no_flute:true,r06_mounted:false,physical:false,installed:false,published:false)
