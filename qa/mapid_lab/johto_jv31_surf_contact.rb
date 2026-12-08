# Isolated placement witness. Never install as a plugin or event callback.
require "digest"
require "json"

def check(ok, why)
  raise why unless ok
end

def read_pinned(path, sha)
  raw = File.binread(path)
  check(Digest::SHA1.hexdigest("blob #{raw.bytesize}\x00" + raw) == sha, "source revision changed")
  raw
end

guard, pilot, edge_spec = ARGV
guard = read_pinned(guard, "61fca0b0882024a231372737fbc38c6e8c05c577")
pilot = read_pinned(pilot, "f979a02711a8e5606fbb88757bfd0598f6146682")
replacements = {
  'TrainerBattle.start(DANCE_ROCKET_TYPE, "Rocket", 0) == true' =>
    'true.equal?(TrainerBattle.start(DANCE_ROCKET_TYPE, "Rocket", 0))',
  'pbReceiveItem(SURF_MACHINE) == true' => 'true.equal?(pbReceiveItem(SURF_MACHINE))'
}
replacements.each do |old, revised|
  check(guard.scan(old).size == 1 && !guard.include?(revised), "exact guard edit drifted")
  guard = guard.sub(old, revised)
end
eval(pilot, TOPLEVEL_BINDING, "pinned-pilot")
eval(guard, TOPLEVEL_BINDING, "pinned-isolated-theater")

ROOM = "johto:hgss:ecruteak_dance_theater".freeze
GENTLEMAN = "johto:hgss:dance_theater_gentleman".freeze
FLAG_WIN = "dance_theater_rocket_defeated".freeze
FLAG_AWARD = "ecruteak_surf_rewarded".freeze
spec = JSON.parse(edge_spec)
EDGES = spec.fetch("edges")
check(EDGES == [8, 9, 10, 24, 25, 26].map { |x| [[x, 11], [x, 12]] }, "wrong trigger placement")
check(spec.fetch("gentleman") == [19, 17] &&
      spec.fetch("speaker_landings") == [[9, 13], [25, 13]], "unreviewed speaker spacing")
check(!File.exist?("Data") && !File.exist?("PBS") && !File.exist?("Plugins"), "no data can be present")

# Test-only in-memory readiness, not an authored marker or install permission.
module ScratchReadiness
  def marker?(path, value)
    pair = [path, value]
    [ [BlueJohtoEcruteak::READY_FILE, BlueJohtoEcruteak::READY_VALUE],
      [BlueJohtoEcruteak::SURF_REWARD_FILE, BlueJohtoEcruteak::SURF_REWARD_VALUE] ].include?(pair) &&
      true.equal?($scratch_ready)
  end
end
BlueJohtoEcruteak.singleton_class.prepend(ScratchReadiness)
$PokemonGlobal = Struct.new(:blue_regions).new

def _INTL(message); message; end
def pbMessage(message); $messages << message; end

module GameData
  class Item
    def self.try_get(id)
      raise "wrong item lookup" unless id.equal?(:HM03)
      $hm
    end
  end
end

module TrainerBattle
  def self.start(*args)
    raise "unexpected trainer" unless args == [:BLUE_JOHTO_DANCE_ROCKET, "Rocket", 0]
    $battles += 1
    $battle_result
  end
end

def pbReceiveItem(*args)
  check(args == [:HM03], "unexpected bag grant")
  check(!$PokemonGlobal.blue_regions.fetch("johto_pilot")[FLAG_AWARD], "receipt written before delivery")
  $bag_attempts += 1
  if $nested
    check(!dispatch(*$nested), "nested trigger re-entered the bag")
  end
  $bag_result
end

# Simulate the placement contract on the six exact authored edges. Do not infer
# a live interpreter event, event ID, movement route, map ID or runtime actor.
def dispatch(room, actor, trigger, a, b)
  return false if $inside || room != ROOM || actor != GENTLEMAN || trigger != :player_step
  return false unless EDGES.include?([a, b])
  flags = BlueJohtoEcruteak.progress
  return false unless flags && true.equal?(flags[FLAG_WIN]) && flags[FLAG_AWARD].nil?
  $inside = true
  begin
    BlueJohtoEcruteak.surf_reward
  ensure
    $inside = false
  end
end

def reset
  $PokemonGlobal.blue_regions = {"version"=>1, "current"=>"JOHTO",
                                  "johto_pilot"=>{"ecruteak_visited"=>true}}
  $messages = []
  $scratch_ready, $battle_result, $bag_result = true, true, true
  $battles = $bag_attempts = 0
  $inside = false
  $nested = nil
  $hm = Struct.new(:move, :field_use).new(:SURF, 4)
end

class PretendsTrue
  def ==(other); other.equal?(true); end
end

EDGES.each do |a, b|
  correct = [ROOM, GENTLEMAN, :player_step, a, b]
  reset
  flags = $PokemonGlobal.blue_regions.fetch("johto_pilot")
  check(!dispatch(*correct) && $bag_attempts.zero?, "pre-win contact changed bag")
  [nil, false, 1, PretendsTrue.new].each do |result|
    $battle_result = result
    check(!BlueJohtoEcruteak.dance_theater_rocket && !flags.key?(FLAG_WIN) &&
          !dispatch(*correct) && $bag_attempts.zero?, "nonliteral battle win leaked reward")
  end
  $battle_result = true
  check(BlueJohtoEcruteak.dance_theater_rocket && flags[FLAG_WIN] == true &&
        !BlueJohtoEcruteak.dance_theater_rocket && $battles == 5, "exact Rocket victory missing or replayed")
  check(!dispatch(ROOM, GENTLEMAN, :player_step, b, a) &&
        !dispatch(ROOM, GENTLEMAN, :player_step, b, [b[0] + 1, b[1]]) &&
        !dispatch(ROOM, "miki", :player_step, a, b) &&
        !dispatch(ROOM, GENTLEMAN, :interact, a, b) &&
        !dispatch("johto:hgss:ecruteak", GENTLEMAN, :player_step, a, b), "invalid placement granted reward")
  $scratch_ready = false
  check(!dispatch(*correct) && $bag_attempts.zero?, "missing readiness still attempted grant")
  $scratch_ready = true
  $hm.field_use = 3
  check(!dispatch(*correct) && $bag_attempts.zero?, "nonreusable item still attempted grant")
  $hm.field_use = 4
  $PokemonGlobal.blue_regions["current"] = "KANTO"
  check(!dispatch(*correct) && $bag_attempts.zero?, "foreign region accepted")
  $PokemonGlobal.blue_regions["current"] = "JOHTO"
  $bag_result = false
  check(!dispatch(*correct) && !flags.key?(FLAG_AWARD) && $bag_attempts == 1, "bag full lost retry")
  $bag_result = PretendsTrue.new
  check(!dispatch(*correct) && !flags.key?(FLAG_AWARD) && $bag_attempts == 2, "nonliteral item receipt accepted")
  $bag_result = true
  $nested = [ROOM, GENTLEMAN, :player_step, *EDGES[(EDGES.index([a, b]) + 1) % EDGES.size]]
  check(dispatch(*correct) && true.equal?(flags[FLAG_AWARD]) && $bag_attempts == 3, "retry failed")
  EDGES.each do |c, d|
    check(!dispatch(ROOM, GENTLEMAN, :player_step, c, d), "another lane repeated the bag grant")
  end
  check($bag_attempts == 3, "postaward bag mutated")
end
check(!File.exist?("Data") && !File.exist?("PBS") && !File.exist?("Plugins"), "fixture created a mount")
puts "JOHTO_JV31_EXACT_SURF_CONTACT_GUARD_OK lanes=6 side_approaches=2 failed_bag_retry=true " \
     "literal_receipt=true nested_refused=true edition=false mounted=false installed=false"
