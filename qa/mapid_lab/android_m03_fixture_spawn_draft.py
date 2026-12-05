"""Check title New Game entry for the disposable seven-map route, no runtime."""
import re
from pathlib import Path
import sys
import zlib

from android_m03_pinned_save_bind import digest
from android_m03_ui_hook_draft import PINS, section_
from windows_boot import Marshal, SCRIPT_SHA, need

START = b"$data_system.start_map_id, $data_system.start_x, $data_system.start_y = [999, 10, 6]"


def add_spawn(load_src):
    need(digest(load_src) == PINS["UI_Load"][1], "not the authentic title implementation")
    branch = re.search(rb"(?m)^([ \t]+)when cmd_new_game(\r?\n)", load_src)
    need(branch is not None, "missing title New Game")
    subsequent = re.search(rb"(?m)^" + re.escape(branch[1]) + rb"when [A-Za-z_][A-Za-z_0-9]*", load_src[branch.end():])
    need(subsequent is not None, "cannot delimit New Game branch")
    start, end = branch.end(), branch.end() + subsequent.start()
    body = load_src[start:end]
    p = re.compile(rb"(?m)^([ \t]+)Game\.start_new(\r?\n)")
    need(len(p.findall(body)) == 1, "missing or ambiguous original new game start")
    amended = p.sub(lambda m: m[1] + START + m[2] + m[0], body, count=1)
    need(b"Game.load(" not in amended, "must not load a save on New Game")
    patched = load_src[:start] + amended + load_src[end:]
    need(b"".join(x for x in patched.splitlines(keepends=True) if x.strip() != START) == load_src,
         "modified other title behavior")
    return patched


def main(stock):
    need(digest(stock) == SCRIPT_SHA, "unexpected original archive")
    m = Marshal(stock)
    rows = m.read()
    need(m.i == len(stock), "unexpected archive framing")
    original = section_(rows, "UI_Load")
    patched = add_spawn(original)
    need(patched.count(START) == 1 and patched.count(b"Game.load(@save_data)") == 1,
         "unsafe title route edit")
    try:
        add_spawn(patched)
    except ValueError:
        pass
    else:
        raise AssertionError("repached or modified original accepted")
    print("MAPID_M03_NEW_GAME_SPAWN_DRAFT_OK start=999,10,6 continue_unchanged=true native=false armed=false")


if __name__ == "__main__":
    main(Path(sys.argv[1]).read_bytes())
