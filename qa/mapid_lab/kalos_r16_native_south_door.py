"""Run authored R16 door command pages through Decades' exact interpreter."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

from qa.mapid_lab.kalos_r16_native_strength_roundtrip import (
    CANDIDATE, ORIGINAL, BUILDER, HOTEL, STOCK, TRIAL,
    authored_action, extract_stock, need, pinned,
)
from server.ruby_marshal import loads

DRY = "9c52a8dfe0ccef5b1c17f9ea1c1a7f10f4b0701f"
COMMANDS = {
    (8172, b"Interpreter"): {
        "execute_script": "8af7a7a4ae764a3e24972df7dbd8bf53c30c533d9756562c959fc12718bd3259",
    },
    (908499, b"Interpreter_Commands"): {
        "execute_command": "513b8efacaf94c44e0bd34915cd1f3d3359ca8cbd7d02719df5236066037216b",
        "command_end": "a6a15061ce942ac8246f1345993296dbe687309261d4001f45aa2e0a3e865909",
        "command_skip": "6d68b92e9ae2712cd31ce5134bdeb3cc3729601f72ea9a0c1b1e807275bcd08c",
        "command_111": "22e00422a78296e3462b5d88b6536251fc878811bb99721962dab693a1357638",
        "command_411": "86937a00406becc7fce9da7875c30c0ffe9ce22ea8b8ca3b1d0671e1dd20af5f",
        "command_201": "a346801156a7d915729ddea3f55ce8c58ec4bcd63ea7ad2431d9ceab39b7dacc",
        "command_355": "0d3487cf803d64729a379f138263066416f29732bf93657a9ae467612dc6fb47",
    },
}


def exact_commands(stock):
    result = []
    for key, pins in COMMANDS.items():
        record = [packed for i, name, packed in loads(stock) if (i, name) == key]
        need(len(record) == 1, "nonunique native command section")
        z = zlib.decompressobj()
        src = z.decompress(record[0], 450_000)
        need(z.eof and not z.unconsumed_tail and not z.unused_data, "invalid command source extent")
        text = src.replace(b"\r\n", b"\n").decode()
        for method, digest in pins.items():
            hits = list(re.finditer(rf"(?m)^([ \t]*)def {method}\b[^\n]*\n[\s\S]*?^\1end\b", text))
            need(len(hits) == 1 and sha256(hits[0].group().encode()).hexdigest() == digest,
                 f"native command changed: {method}")
            result.append(hits[0].group())
    return "class InterpreterProbe\n" + "\n".join(result) + "\nend\n"


# Separate Python process: the geometry verifier insists every module resolve
# to its own pinned author scratch root, not to this QA branch's checkout.
CAPTURE = r'''
import json
from pathlib import Path
import subprocess
import sys
import types

def need(ok, why):
    if not ok:
        raise ValueError(why)

def get(parts, target):
    url = "https://raw.githubusercontent.com/" + "/".join(parts)
    subprocess.run(["curl","--proto","=https","--tlsv1.2","-fsS","--retry","2",
                    "--max-time","30","--max-filesize","2500000",url,"-o",str(target)],
                    check=True, timeout=68)

shim=types.ModuleType("kalos_two_rewards_portability")
shim.get, shim.need = get, need
sys.modules[shim.__name__] = shim
verifier, source, output = map(Path,sys.argv[1:])
scope={"__name__":"instrumented_port_proof"}
exec(compile(verifier.read_text(),str(verifier),"exec"),scope)
scope["fetch"](source)
maps=scope["prove"](source)
def capture(room, event_id):
    row=maps[room][event_id].attrs
    p=row["@pages"][0].attrs
    def text(value):
        return value.decode() if isinstance(value,bytes) else value
    return {"id":row["@id"],"xy":[row["@x"],row["@y"]],"trigger":p["@trigger"],
            "ops":[[op.attrs["@code"],op.attrs["@indent"],
                    [text(v) for v in op.attrs["@parameters"]]] for op in p["@list"]]}
output.write_text(json.dumps({
    "entry":capture("R16",2), "exit":capture("LOST_HOTEL_SUL",1),
    "r15":capture("R16",1)
}),encoding="utf-8")
'''


def capture_ports(dry, tmp):
    raw = pinned(dry, DRY).decode()
    # Capture only the already verified Marshal-roundtrip objects. The
    # original source checks and generated page checks all run first.
    end = '\n\nif __name__ == "__main__":'
    need(raw.count(end) == 1 and raw.count("    check_runtime(root)\n") == 1,
         "exact port proof boundary drift")
    probe = tmp/"instrumented.py"
    probe.write_text(raw.replace(end, "\n    return result" + end), encoding="utf-8")
    program = tmp/"capture.py"
    program.write_text(CAPTURE, encoding="utf-8")
    inputs, output = tmp/"pinned-author", tmp/"ports.json"
    inputs.mkdir()
    subprocess.run([sys.executable, "-B", str(program), str(probe), str(inputs), str(output)],
                   cwd=tmp, check=True, timeout=190)
    return output


GATE_TRIAL = r'''
require "json"
load "commands.rb"
pages = JSON.parse(File.read(ARGV.fetch(4)))
PageCommand = Struct.new(:code,:indent,:parameters)
NativeTransfer = Struct.new(:in_battle,:player_transferring,:message_window_showing,:transition_processing,
                            :player_new_map_id,:player_new_x,:player_new_y,:player_new_direction,:transition_name)
class << Graphics
  def freeze; $fades += 1; end
end
def pbMessage(message, *); $messages << message; end
class InterpreterProbe
  def begin_page(page)
    @event_id = page.fetch("id")
    @list = page.fetch("ops").map { |r| PageCommand.new(*r) }
    @branch = {}
    @index = 0
    @main = false
  end
  def poll
    50.times do
      return :done unless @list
      return :frame unless execute_command
      @index += 1
    end
    raise "native executor did not reach a transfer or end"
  end
  def end_follower_overrides; end
end
entry, exit_, r15 = pages.values_at("entry","exit","r15")
check(entry.values_at("id","xy","trigger") == [2,[24,8],1] &&
      exit_.values_at("id","xy","trigger") == [1,[11,16],1] &&
      r15.values_at("id","trigger") == [1,1], "unexpected native Touch boundaries")
check(entry.fetch("ops") == [[111,0,[12,"BlueKalosLostHotel.south_open?"]],
      [201,1,[0,5095,11,15,8,0]],[0,1,[]],[411,0,[]],
      [355,1,["BlueKalosLostHotel.south_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "unexpected scripts or commands in this QA-only executor")
check(exit_.fetch("ops") == [[201,0,[0,5125,24,9,2,0]],[0,0,[]]] &&
      r15.fetch("ops") == [[201,0,[0,5124,25,25,8,0]],[0,0,[]]],
      "return uses unexpected commands")

def start_native(page, field=nil)
  $game_temp = NativeTransfer.new(false,false,false,false)
  $game_temp[field] = true if field
  $messages, $fades = [], 0
  InterpreterProbe.new.tap { |i| i.begin_page(page) }
end
def destination
  [:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction].map { |key| $game_temp[key] }
end
def transfer_once(p, expected)
  check(p.poll == :frame && $game_temp.player_transferring && destination == expected && $fades == 1,
        "native transfer destination or timing mismatch")
  $game_temp.player_transferring = false
  $game_temp.transition_processing = false
  check(p.poll == :done && !$game_temp.player_transferring && $fades == 1 && $messages.empty?,
        "duplicate transfer or unlock branch leaked its obstruction message")
end

boulder=reset
before = start_native(entry)
check(before.poll == :done && $messages.one? && $messages.first.include?("Strength") &&
      !$game_temp.player_transferring && $fades.zero?, "locked stair passed or wrong refusal")
$factory=false
closed = start_native(entry)
check(closed.poll == :done && $messages.one? && $messages.first.include?("fábrica") &&
      !$game_temp.player_transferring, "closed factory passed or wrong refusal")
$factory=true
check(InterpreterProbe.new.run(action) && H.south_open? &&
      $PokemonMap.movedEvents[[5125,3601]] == [25,9,8,false], "did not use actual stock boulder chain")
transfer_once(start_native(entry),[5095,11,15,8])
[:player_transferring,:message_window_showing,:transition_processing].each do |field|
  paused = start_native(entry,field)
  check(paused.poll == :frame && destination == [nil,nil,nil,nil] && $fades.zero?,
        "busy engine frame mutated destination")
  $game_temp[field] = false
  transfer_once(paused,[5095,11,15,8])
end
during_battle = start_native(entry,:in_battle)
check(during_battle.poll == :done && !$game_temp.player_transferring && destination == [nil,nil,nil,nil],
      "in-battle transfer was not suppressed")
$flags.delete(RECEIPT)
$factory=false
$ready=false
$game_map = Map.new(5095,{})
check(!H.south_open?, "missing unmounted control")
transfer_once(start_native(exit_),[5125,24,9,2])
$game_map = Map.new(5125,{})
transfer_once(start_native(r15),[5124,25,25,8])
check(!File.exist?("Data") && !File.exist?("PBS") && !File.exist?("Plugins"), "unexpected mount or save")
puts "KALOS_R16_EXACT_STOCK_SOUTH_DOOR_OK authored_touch_pages=3 native_commands=8 locked_branches=2 real_strength_required=true busy_frames=3 unconditional_returns=2 mounted=false save_files=0"
'''


def verify(archive, dry):
    regions = Path(__file__).resolve().parents[2]/"scripts/regions"
    guard = pinned(regions/"KalosLostHotel.rb", HOTEL).decode()
    action = authored_action(pinned(regions/"kalos_lost_hotel.py", BUILDER).decode())
    stock = pinned(archive, STOCK)
    need(guard.count(ORIGINAL) == 1 and TRIAL.count("\npuzzle = InterpreterProbe.new\n") == 1,
         "previous native witness boundary drift")
    harness = TRIAL.split("\npuzzle = InterpreterProbe.new\n",1)[0] + GATE_TRIAL
    with TemporaryDirectory(prefix="kalos-r16-south-door-") as temp:
        root = Path(temp)
        pages = capture_ports(dry,root)
        files = {"movement.rb":extract_stock(stock),"commands.rb":exact_commands(stock),
                 "runtime.rb":guard.replace(ORIGINAL,CANDIDATE),"trial.rb":harness}
        for name, text in files.items():
            (root/name).write_text(text,encoding="utf-8")
        subprocess.run(["ruby","trial.rb","movement.rb","runtime.rb",action,"candidate",str(pages)],
                       cwd=root,check=True,timeout=30)


if __name__ == "__main__":
    verify(*map(Path,sys.argv[1:]))
