"""Dry-run placement of the native Save and Continue witnesses; no launch."""
import re
import sys
from pathlib import Path
import zlib

from android_m03_pinned_save_bind import digest
from windows_boot import Marshal, SCRIPT_SHA, need

PINS = {
    "UI_Save": (413707, "ae577335d8ed8e793d0b45104c3c405662c998f1f1b351624e74f85b1928238b"),
    "UI_Load": (588613, "f4c3cf00482ad96fd162f8aff3af8a25a78c4389c1223a7713597c99deac71ce"),
}
SAVE = b"BlueM03Observer.before_save"
SAVED = b'BlueM03Observer.after_ui("saved")'
LOADED = b'BlueM03Observer.after_ui("resumed")'


def section_(rows, title):
    ident, sha = PINS[title]
    hits = [row for row in rows if row[:2] == [ident, title.encode("ascii")]]
    need(len(hits) == 1, "missing exact interface section")
    text = zlib.decompress(hits[0][2])
    need(digest(text) == sha, "native interface section changed")
    return text


def with_hooks(save, load):
    for tag, section in (("UI_Save", save), ("UI_Load", load)):
        need(digest(section) == PINS[tag][1], "modified interface section")
    save_header = re.search(rb"(?m)^([ \t]*)def pbSaveScreen(?:\([^\r\n]*\))?[ \t]*\r?$", save)
    need(save_header is not None and b"class PokemonSaveScreen" in save[:save_header.start()],
         "could not identify pause-menu save method")
    save_head, save_body = save[:save_header.start()], save[save_header.start():]
    p = re.compile(rb"(?m)^([ \t]+)if Game\.save(\r?\n)")
    need(len(p.findall(save_body)) == 1, "ambiguous UI Save call")
    patched_save = save_head + p.sub(
        lambda m: m[1] + SAVE + m[2] + m[0] + m[1] + b"  " + SAVED + m[2], save_body, count=1)
    cont = re.search(rb"(?m)^([ \t]*)when cmd_continue[ \t]*\r?\n", load)
    need(cont is not None, "missing title Continue selection")
    end = re.search(rb"(?m)^" + re.escape(cont[1]) + rb"when [^\r\n]+", load[cont.end():])
    need(end is not None, "missing next title command")
    a, b = cont.end(), cont.end() + end.start()
    p = re.compile(rb"(?m)^([ \t]+)Game\.load\(@save_data\)(\r?\n)")
    need(len(p.findall(load[a:b])) == 1, "ambiguous title Continue call")
    patched_load = load[:a] + p.sub(lambda m: m[0] + m[1] + LOADED + m[2], load[a:b], count=1) + load[b:]
    for old, new in ((save, patched_save), (load, patched_load)):
        restored = b"".join(line for line in new.splitlines(keepends=True)
                            if line.strip() not in (SAVE, SAVED, LOADED))
        need(restored == old, "unexpected edits outside witnesses")
    return patched_save, patched_load


def main(stock):
    need(digest(stock) == SCRIPT_SHA, "stock archive hash changed")
    marshaler = Marshal(stock)
    rows = marshaler.read()
    need(marshaler.i == len(stock), "unexpected bytes after archive")
    save, load = (section_(rows, tag) for tag in ("UI_Save", "UI_Load"))
    s, l = with_hooks(save, load)
    need(s.count(SAVE) == s.count(SAVED) == l.count(LOADED) == 1, "missing witness")
    for altered in ((save + b"# drift", load), (save, load + b"# drift")):
        try:
            with_hooks(*altered)
        except ValueError:
            continue
        raise AssertionError("modified source accepted")
    print("MAPID_M03_NATIVE_UI_HOOK_DRAFT_OK saved=1 continued=1 negative=2 armed=false executed=false")


if __name__ == "__main__":
    main(Path(sys.argv[1]).read_bytes())
