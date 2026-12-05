"""M03: assemble the pinned script pieces for the seven-map QA copy in memory.

Two boot modes are checked. Both remain inert at Main. No runnable package or
stock binary is written or uploaded. This does not prove real JoiPlay access.
"""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import zlib

from android_m03_pinned_save_bind import SAVE_SECTION, rewrite_section
from android_m03_ui_hook_draft import PINS, section_, with_hooks
from windows_boot import Marshal, RubyString, SCRIPT_SHA, dump, need

DISABLED_MAIN = b'raise "M03 fixture is not armed for gameplay"\n'
ID_PATTERN = re.compile(r"[0-9a-f]{24}", re.ASCII)


def rows_(raw):
    d = Marshal(raw)
    rows = d.read()
    need(isinstance(rows, list) and d.i == len(raw), "unverified archive structure")
    need(all(isinstance(x, list) and len(x) == 3 for x in rows), "invalid script row")
    return rows


def compile_check(code):
    subprocess.run(["ruby", "-c"], input=code, stdout=subprocess.DEVNULL, check=True)


def assemble(stock, directory_helper, observer, nonce, boot, mode, expected_sha=None):
    need(hashlib.sha256(stock).hexdigest() == SCRIPT_SHA, "wrong original archive")
    need(ID_PATTERN.fullmatch(boot) is not None and ID_PATTERN.fullmatch(nonce) is not None and boot != nonce,
         "wrong boot or run token")
    original = rows_(stock)
    save_source, load_source = (section_(original, name) for name in ("UI_Save", "UI_Load"))
    save_ui, load_ui = with_hooks(save_source, load_source)
    target = [i for i, row in enumerate(original) if row[:2] == [SAVE_SECTION, b"SaveData"]]
    main = [i for i, row in enumerate(original) if row[1] == b"Main"]
    need(len(target) == len(main) == 1, "ambiguous SaveData or Main")
    save_data, _ = rewrite_section(zlib.decompress(original[target[0]][2]), directory_helper, nonce, mode, expected_sha)
    root = f"/storage/emulated/0/Download/BlueMapIDM03-{nonce}"
    digest = f'"{expected_sha}"' if expected_sha is not None else "nil"
    need(b"module BlueM03Observer" in observer and b"System.data_directory" not in observer,
         "observer must use the explicit save directory")
    bind = f'\nBlueM03Observer.bind("{root}", "{nonce}", "{boot}", mode: :{mode}, digest: {digest})\n'.encode("ascii")
    composite = save_data.rstrip() + b"\n\n" + observer.rstrip() + b"\n" + bind
    replacements = {SAVE_SECTION: composite, PINS["UI_Save"][0]: save_ui,
                    PINS["UI_Load"][0]: load_ui, original[main[0]][0]: DISABLED_MAIN}
    for patched in replacements.values():
        compile_check(patched)
    result = [
        [row[0], row[1], RubyString(zlib.compress(replacements[row[0]]))] if row[0] in replacements else row
        for row in original
    ]
    image = b"\x04\x08" + dump(result)
    decoded = rows_(image)
    need(len(original) == len(decoded), "section count changed")
    actual_changes = set()
    for before, after in zip(original, decoded):
        need(before[:2] == after[:2], "section order changed")
        if before[2] != after[2]:
            actual_changes.add(before[0])
            need(zlib.decompress(after[2]) == replacements[before[0]], "incorrect section after assembly")
    need(actual_changes == set(replacements), "unexpected changed sections")
    need(zlib.decompress(decoded[main[0]][2]) == DISABLED_MAIN, "gameplay must remain disabled")
    return image, len(actual_changes)


def main(stock):
    base = Path(__file__).parent
    args = (stock, (base/"android_m03_explicit_save_root.rb").read_bytes(),
            (base/"android_m03_explicit_observer.rb").read_bytes())
    assert assemble(*args, "a1"*12, "b2"*12, "new")[1] == 4
    assert assemble(*args, "a1"*12, "c3"*12, "continue", "fe"*32)[1] == 4
    for boot, mode, sha in [("a1"*12, "new", None), ("b2"*12, "continue", None)]:
        try:
            assemble(*args, "a1"*12, boot, mode, sha)
        except ValueError:
            continue
        raise AssertionError("unverified boot accepted")
    print("MAPID_M03_INERT_OBSERVERS_COMPOSED modes=2 sections=4 negative=2 native=false armed=false")


if __name__ == "__main__":
    main(Path(sys.argv[1]).read_bytes())
