"""MapID source QA: bind only the authenticated Decades SaveData slot.

This is a rehearsal: the CLI evaluates bytes and writes no script archive.
No Android runtime, stock save or phone participate.
"""
import hashlib
import re
import sys
import zlib
from pathlib import Path

from windows_boot import Marshal, RubyString, SCRIPT_SHA, need

SAVE_SECTION = 352320
SECTION_SHA = "124d9c4633a7179cb75d79127f6517215941fdd7925a4b7c1ea254a1b837bc87"
NEWLINE = b"\r\n"
TOKEN = re.compile(r"[0-9a-f]{24,32}", re.ASCII)
OLD = (
    b'  FILE_PATH = if File.directory?(System.data_directory)\n'
    b'                System.data_directory + "/Game.rxdata"\n'
    b'              else\n'
    b'                "./Game.rxdata"\n'
    b'              end'
).replace(b"\n", NEWLINE)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def rewrite_section(section, helper, nonce, mode, slot_digest=None):
    need(digest(section) == SECTION_SHA, "SaveData section is not the pinned original")
    need(TOKEN.fullmatch(nonce) is not None, "invalid profile token")
    need(mode == "new" and slot_digest is None or
         mode == "continue" and isinstance(slot_digest, str) and
         re.fullmatch(r"[0-9a-f]{64}", slot_digest) is not None, "invalid test mode")
    need(b"module BlueM03ExplicitSaveRoot" in helper, "explicit save-root helper missing")
    # Only the QA assembler can select a nonce. Stock code never gets this path.
    root = f"/storage/emulated/0/Download/BlueMapIDM03-{nonce}"
    wanted_sha = f'"{slot_digest}"' if slot_digest else "nil"
    binding = (
        f'  FILE_PATH = BlueM03ExplicitSaveRoot.slot!("{root}", '
        f'"{nonce}", mode: :{mode}, expected_sha: {wanted_sha})'
    ).encode("ascii")
    need(section.count(OLD) == 1, "missing or duplicated FILE_PATH anchor")
    patched = section.replace(OLD, binding)
    need(b"System.data_directory" not in patched and b"./Game.rxdata" not in patched,
         "stock save fallback remains in SaveData")
    return helper.rstrip() + b"\n\n" + patched, binding


def inspect_archive(stock, helper):
    need(digest(stock) == SCRIPT_SHA, "not the original Decades archive")
    decoder = Marshal(stock)
    rows = decoder.read()
    targets = [r for r in rows if r[0] == SAVE_SECTION and r[1] == b"SaveData"]
    need(decoder.i == len(stock) and len(targets) == 1, "expected a single SaveData section")
    section = zlib.decompress(targets[0][2])
    nonce = "bd" * 12
    for mode, slot_digest in (("new", None), ("continue", "45" * 32)):
        patched, binding = rewrite_section(section, helper, nonce, mode, slot_digest)
        body = patched.split(b"module SaveData" + NEWLINE, 1)[1]
        original_body = section.split(b"module SaveData" + NEWLINE, 1)[1]
        need(body.replace(binding, OLD, 1) == original_body,
             "changed SaveData code outside the tested slot")
        need(body.count(binding) == 1, "expected a unique explicit slot")
    for section_bytes, token, mode, sha in [
        (section + b"\n# Not pinned", nonce, "new", None),
        (section, "../outside", "new", None),
        (section, nonce, "continue", None),
        (section, nonce, "new", "45" * 32),
    ]:
        try:
            rewrite_section(section_bytes, helper, token, mode, sha)
        except ValueError:
            continue
        raise AssertionError("invalid or altered SaveData input accepted")
    # Identify remaining call sites that need source review before any real boot.
    path_refs = []
    for row in rows:
        if row[0] != SAVE_SECTION and row[2] and b"Game.rxdata" in zlib.decompress(row[2]):
            path_refs.append(row[0])
    print("M03_DIRECT_SAVE_PATH_REFERENCE_SECTIONS", ",".join(map(str, path_refs)) or "none")
    print("MAPID_M03_PINNED_SAVE_BIND_OK modes=2 negative=4 native=false installed=false")


if __name__ == "__main__":
    assert len(sys.argv) == 2
    helper = Path(__file__).with_name("android_m03_explicit_save_root.rb").read_bytes()
    inspect_archive(Path(sys.argv[1]).read_bytes(), helper)
