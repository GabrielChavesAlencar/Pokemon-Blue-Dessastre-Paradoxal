"""Run pinned stock SaveData IO against synthetic data, in two fresh Ruby processes."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

from android_m03_inert_observer_assembly import rows_
from android_m03_normal_boot_contract import PREFIX, build, guard
from windows_boot import SCRIPT_SHA, need

DIRECT = {
    352320: ("SaveData", 2),
    456061: ("SaveData_Conversion", 1),
    312799: ("StartGame", 2),
    588613: ("UI_Load", 2),
    413707: ("UI_Save", 2),
}
RUBY = r'''
require "ostruct"
def validate(*); end
def pbMessage(*); end
def _INTL(value); value; end
module Graphics
  def self.frame_reset; end
end
module SaveData
  def self.compile_save_hash; { fixture: ENV.fetch("M03_VALUE") }; end
  def self.run_conversions(_); false; end
end
$PokemonGlobal = OpenStruct.new
$game_system = OpenStruct.new(save_count: 0)
$data_system = OpenStruct.new(magic_number: 271)
$stats = Object.new
def $stats.set_time_last_saved; end
$player = Object.new
'''

def proof(stock):
    need(hashlib.sha256(stock).hexdigest() == SCRIPT_SHA, "unexpected original archive")
    by_name, refs = {}, {}
    for ident, label, raw in rows_(stock):
        if not raw:
            continue
        name, code = label.decode("utf-8"), zlib.decompress(raw)
        by_name[name] = code
        lines = [line for line in code.splitlines()
                 if b'SaveData::FILE_PATH' in line or b'Game.rxdata' in line]
        if lines:
            refs[ident] = (name, len(lines))
    need(refs == DIRECT, "unreviewed stock path call sites")
    nonce = "93"*12
    with TemporaryDirectory(prefix="m03-stock-save-io-") as tmp:
        parent = Path(tmp).resolve()
        root = parent / (PREFIX + nonce)
        root.mkdir()
        for name in ("Plugins", "Data", "MapID-Preview-Saves"):
            (root / name).mkdir()
        (root / "mapid-preview-owner").write_text(nonce + "\n", encoding="ascii")
        external = root / "Game.rxdata"
        decoy = b"legacy sentinel; no Ruby object"
        external.write_bytes(decoy)
        archive = rows_(build(stock, guard(root.as_posix(), nonce)))
        installed = {x[1]: zlib.decompress(x[2]) for x in archive if x[2]}
        for name in ("StartGame", "UI_Save", "UI_Load", "SaveData_Conversion"):
            need(installed[name.encode()] == by_name[name], "stock caller changed")
        game_save = re.search(rb"(?m)^  def self\.save\(save_file = SaveData::FILE_PATH, safe: false\)\r?\n.*?^  end\r?$",
                              by_name["StartGame"], re.S)
        emergency = re.search(rb"(?m)^def pbEmergencySave\r?\n.*?^end\r?$", by_name["UI_Save"], re.S)
        need(game_save is not None and emergency is not None, "could not extract pinned callers")
        pre = zlib.decompress(archive[0][2]) + b"\n" + installed[b"SaveData"] + b"\n"
        pre += RUBY.encode() + b"\nmodule Game\n" + game_save.group() + b"\nend\n" + emergency.group() + b"\n"
        commands = [
            ('first', b'raise if SaveData.exists?\nraise unless Game.save\nraise unless SaveData.exists?\n'),
            ('second', b'''
raise unless SaveData.read_from_file(SaveData::FILE_PATH) == {fixture: "first"}
pbEmergencySave
raise unless SaveData.read_from_file(SaveData::FILE_PATH) == {fixture: "second"}
raise unless SaveData.read_from_file(SaveData::FILE_PATH + ".bak") == {fixture: "first"}
'''),
        ]
        for value, command in commands:
            result = subprocess.run(["ruby"], input=pre + command, cwd=root, capture_output=True,
                                    env={"M03_VALUE":value}, timeout=15)
            need(result.returncode == 0 and not result.stderr, result.stderr.decode(errors="replace"))
            need(external.read_bytes() == decoy, "stock IO touched the wrong slot")
        paths = {p.name for p in (root / "MapID-Preview-Saves").iterdir()}
        need(paths == {"Game.rxdata", "Game.rxdata.bak"}, "unexpected fresh-process save paths")
    print("M03_STOCK_SAVE_IO_OK sessions=2 normal_save=ok reload=ok emergency_backup=ok outside_untouched=true native=false")

if __name__ == "__main__":
    proof(Path(sys.argv[1]).read_bytes())
