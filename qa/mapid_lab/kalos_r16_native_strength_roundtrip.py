"""Detached Kalos R16 exact stock Strength/Interpreter movement witness."""
import ast
from hashlib import sha1, sha256
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

from server.ruby_marshal import loads

STOCK = "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
HOTEL = "d4a98fda28b6788e6f001a7ddd19db6b333e6f9c"
BUILDER = "6b588664a8fa2f9d876f0fcdf8c4731111087525"
SECTIONS = {
    (8172, b"Interpreter"): {
        "get_character": "53121b3cd0b36131abf8c6612d7b74ba871b0e869efe6787adbfc7a4c361664d",
        "get_self": "ced21690c0e13bc47d11ac7445867dfee508450e02696757ec7b3056fc2381c8",
        "pbPushThisBoulder": "8b30b5b8ba6e499c9e15cad0a6b0cd85fc1714103411389606b40e1093739908",
        "pbPushThisEvent": "78342d6e034d0e8f1d78a9407fba83123bb00cd3f46cff39a02ac51e4fdbd5e5",
    },
    (908398, b"Overworld_FieldMoves"): {
        "pbStrength": "c5d50f3b2849ce10a0d0744fdcff776205d19104bf54bc883a41d6e03f0cbc41",
        "pbCheckHiddenMoveBadge": "280e0d5f2fded512c3053c05a331b8634cc8ad683784e7f46d112e8857240f10",
    },
}
META = "561f4bf84f477951aa8dc41da0497dba574b1e5dde303ff719b009216899df14"

ORIGINAL = """      return false unless boulder_context?(*context, TARGET)
      local["kalos_hotel_r16_boulder_moved"] = true"""
CANDIDATE = """      return false unless boulder_context?(*context, TARGET) && true.equal?(native.strengthUsed)
      moved = native.movedEvents if native.respond_to?(:movedEvents)
      return false unless moved.is_a?(Hash) && false.equal?(event.through) &&
                          moved[[MAP_R16, BOULDER]] == [*TARGET, event.direction, false]
      local["kalos_hotel_r16_boulder_moved"] = true"""


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pinned(p, hash_):
    b = p.read_bytes()
    need(sha1(f"blob {len(b)}\0".encode() + b).hexdigest() == hash_, f"pin mismatch: {p.name}")
    return b


def extract_stock(blob):
    rows = {}
    for i, name, packed in loads(blob):
        if not packed:
            continue
        need((i, name) not in rows, "duplicate source archive entry")
        z = zlib.decompressobj()
        text = z.decompress(packed, 400_000)
        need(z.eof and not z.unused_data and not z.unconsumed_tail, "invalid source archive entry")
        rows[i, name] = text.replace(b"\r\n", b"\n").decode()
    out = []
    for key, pins in SECTIONS.items():
        r = rows[key]
        owned = []
        for method, digest in pins.items():
            matches = re.findall(rf"(?m)^([ \t]*)def {method}\b[^\n]*\n[\s\S]*?^\1end\b", r)
            need(len(matches) == 1, f"nonunique {method}")
            hit = re.search(rf"(?m)^([ \t]*)def {method}\b[^\n]*\n[\s\S]*?^\1end\b", r).group()
            need(sha256(hit.encode()).hexdigest() == digest, f"native method changed: {method}")
            owned.append(hit)
        out.append("\n".join(owned))
    src = rows[953771,b"Overworld_Metadata"]
    metadata = re.search(r"(?m)^class PokemonMapMetadata\b[\s\S]*?^end\b", src).group()
    need(sha256(metadata.encode()).hexdigest() == META, "native persisted-event state changed")
    opts = [line.strip() for src in rows.values() for line in src.splitlines()
            if re.match(r"\s*(FIELD_MOVES_COUNT_BADGES|BADGE_FOR_STRENGTH)\s*=", line)]
    need(len(opts) == 2 and set(re.sub(r"\s+", " ", s) for s in opts) ==
         {"FIELD_MOVES_COUNT_BADGES = true", "BADGE_FOR_STRENGTH = 0"}, "native Strength settings differ")
    return ("class InterpreterProbe\n" + out[0] + "\nend\n" + out[1] + "\n" +
            metadata + "\nmodule Settings\n" + "\n".join(opts) + "\nend\n")


def authored_action(builder):
    a = {i.targets[0].id:i.value for i in ast.parse(builder).body
         if isinstance(i, ast.Assign) and isinstance(i.targets[0], ast.Name)}
    script = ast.literal_eval(a["BOULDER_SCRIPT"])
    areas = dict(zip(map(ast.literal_eval, a["ACTIONS"].keys), a["ACTIONS"].values))
    row = areas["R16"].elts[0].elts
    north = ast.literal_eval(areas["LOST_HOTEL_NORTE"])
    south = ast.literal_eval(areas["LOST_HOTEL_SUL"])
    need(ast.literal_eval(a["BOULDER"]) == 3601 and row[0].id == "BOULDER" and
         ast.literal_eval(ast.Tuple(elts=row[1:])) == ((25,10),"HOTEL_R16_BOULDER",None) and
         script == "BlueKalosLostHotel.push(get_self, lambda { pbStrength }, lambda { pbPushThisBoulder })" and
         north[:2] == ((3601,(7,10),"HOTEL_PUNK_RUI","battle(:rui)"),(3602,(18,7),"HOTEL_PUNK_LIA","battle(:lia)")) and
         south[:2] == ((3601,(8,9),"HOTEL_PUNK_TEO","battle(:teo)"),(3602,(16,4),"HOTEL_FLING","fling(get_self)")),
         "authored Action provenance drift")
    return script


TRIAL = r'''
require "digest"
stock, runtime, action, mode = ARGV
load stock
load runtime

def check(ok, why)
  raise why unless ok
end

module BlueKalosAutumnRoutes
  def self.flags; $flags; end
  def self.open?; $factory; end
end
module BlueKalosOpening
  def self.regional_state; $flags; end
end
module BlueKalosCyllageField
  HM_CANDIDATES = [:HM04].freeze
  def self.strength_item?(id); id == :HM04; end
  def self.route_open?; $cliff; end
end
module BlueRegions
  def self.field_access(state, region, move, usable)
    check(state.equal?($flags) && [region, move, usable] == ["KALOS", "STRENGTH", true], "regional boundary changed")
    $cliff ? :allowed : :invalid
  end
end
module Graphics
  def self.update; $trace << :graphics; end
end
module Input
  def self.update; $trace << :input; end
end
module FixtureReadiness
  def ready?; $ready; end
end

H = BlueKalosLostHotel
H.singleton_class.prepend(FixtureReadiness)
RECEIPT = "kalos_hotel_r16_boulder_moved".freeze
# RPG event / character facades capture the exact native interpreter's effects.
Map = Struct.new(:map_id, :events)
Mon = Struct.new(:name) do
  def egg?; false; end
  def fainted?; false; end
  def hasMove?(m); m == :STRENGTH; end
end
Player = Struct.new(:party, :name, :badge_count, :badges) do
  def get_pokemon_with_move(move); party.find { |p| p.hasMove?(move) }; end
end
Event = Struct.new(:id, :map_id, :name, :x, :y, :direction, :through, :blocked) do
  def can_move_in_direction?(d, strict)
    check(d == 8 && true.equal?(strict), "push was not strict north")
    $trace << :passability
    !blocked
  end
  def move_up; self.y -= 1; self.direction = 8; $trace << :move; end
  def moving?; false; end
  def moveto(x, y); self.x = x; self.y = y; end
  def turn_up; self.direction = 8; end
end
Actor = Struct.new(:x, :y, :direction, :facing) do
  def pbFacingEvent(ignore)
    check(ignore, "must face while currently interpreting event")
    facing
  end
  def lock; $trace << :lock; end
  def unlock; $trace << :unlock; end
end
class InterpreterProbe
  def run(action)
    @event_id = 3601
    instance_eval(action)
  end
end

def _INTL(s); s; end
def pbMessage(*); end
def pbConfirmMessage(*); $trace << :confirm; $confirm; end
def pbSEPlay(*args)
  check(args == ["Strength push"], "wrong native move effect")
  $trace << :sound
end
def pbUpdateSceneMap; $trace << :scene; end

def reset
  $flags = {"cyllage_strength_hm" => "HM04"}
  $trace = []
  $ready = $factory = $cliff = $confirm = true
  e = Event.new(3601, 5125, "HOTEL_R16_BOULDER", 25, 10, 2, false, false)
  $game_map = Map.new(5125, {3601=>e})
  $game_player = Actor.new(25, 11, 8, e)
  $PokemonMap = PokemonMapMetadata.new
  $player = Player.new([Mon.new("HM user")], "QA", 0, [])
  $stats = Struct.new(:strength_push_count).new(0)
  $bag = [:HM04]
  def $bag.has?(x); include?(x); end
  e
end

puzzle = InterpreterProbe.new
e = reset
coordinate_only = InterpreterProbe.new
def coordinate_only.pbPushThisBoulder
  get_self.move_up
  true
end
result = coordinate_only.run(action)
check($PokemonMap.movedEvents.empty?, "unexpected native movement witness")
if mode == "prior"
  check(result && H.south_open?, "prior coordinate-only gap not reproduced")
  puts "KALOS_R16_PRIOR_COORDINATE_ONLY_GAP_REPRODUCED"
  exit
end
check(!result && !H.south_open? && !$flags.key?(RECEIPT), "unattested coordinate change opened gate")

e = reset
$cliff = false
check(!puzzle.run(action) && $trace.empty? && !H.south_open?, "real badge policy bypassed")
$cliff = true
$confirm = false
check(!puzzle.run(action) && $trace == [:confirm] && !H.south_open?, "cancelling permitted movement")
$trace.clear
$confirm = true
e.blocked = true
check(!puzzle.run(action) && $trace == [:confirm, :passability] && $stats.strength_push_count == 0 &&
      $PokemonMap.movedEvents.empty? && !H.south_open?, "native truthy return awarded obstructed push")
$trace.clear
e.blocked = false
check(puzzle.run(action) && $trace == [:passability,:move,:sound,:lock,:graphics,:input,:scene,:unlock] &&
      H.south_open? && $PokemonMap.movedEvents == {[5125,3601]=>[25,9,8,false]} &&
      $stats.strength_push_count == 1, "native move, persisted coordinates and gate were not atomic")
check(!puzzle.run(action) && $stats.strength_push_count == 1, "same event opened twice")
metadata = Marshal.load(Marshal.dump($PokemonMap))
restored = Event.new(3601, 5125, "HOTEL_R16_BOULDER",25,10,2,false,false)
$game_map = Map.new(5125, {3601=>restored})
metadata.updateMap
check([restored.x,restored.y,restored.direction,restored.through] == [25,9,8,false],
      "native event state did not restore")
other = Event.new(3601, 5095, "HOTEL_PUNK_TEO",8,9,2,false,false)
$game_map = Map.new(5095, {3601=>other})
metadata.updateMap
check([other.x,other.y] == [8,9], "same slot from South Hotel received Route 16 movement")
check(!File.exist?("Data") && !File.exist?("PBS") && !File.exist?("Plugins"), "unexpected runtime files")
puts "KALOS_R16_NATIVE_INTERPRETER_ROUNDTRIP_OK map=5125 event=3601 south_wing=5095 native_method_calls=true cold_memory_roundtrip=true runtime_mount=false"
'''


def verify(scripts):
    repo = Path(__file__).resolve().parents[2]
    author = repo/"scripts/regions"
    source = pinned(author/"KalosLostHotel.rb", HOTEL).decode()
    script = authored_action(pinned(author/"kalos_lost_hotel.py", BUILDER).decode())
    need(source.count(ORIGINAL) == 1 and CANDIDATE not in source, "candidate anchor drift")
    candidate = source.replace(ORIGINAL, CANDIDATE)
    need(candidate.replace(CANDIDATE, ORIGINAL) == source, "authorized single-splice boundary changed")
    with TemporaryDirectory(prefix="blue-kalos-native-strength-") as d:
        tmp = Path(d)
        for name, text in {
            "original.rb": source, "candidate.rb": candidate, "native.rb": extract_stock(pinned(scripts, STOCK)),
            "fixture.rb": TRIAL
        }.items():
            (tmp/name).write_text(text, encoding="utf-8")
        for label, filename in (("prior", "original.rb"), ("candidate", "candidate.rb")):
            subprocess.run(["ruby", "fixture.rb", "native.rb", filename, script, label], cwd=tmp,
                           check=True, timeout=20)
    print("KALOS_R16_DETACHED_GUARD_CANDIDATE_OK patch=reversible candidate_sha256=" +
          sha256(candidate.encode()).hexdigest() + " published=false")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
