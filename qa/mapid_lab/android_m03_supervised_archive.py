"""QA-only preparation of a supervised candidate in memory.

This command checks bytes and runs only the early refusal in synthetic scratch.
No game process, file export, install, transfer, or authorization to launch.
"""
from hashlib import sha256
import subprocess
import sys
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

from android_m03_inert_observer_assembly import DISABLED_MAIN, ID_PATTERN, assemble, compile_check, rows_
from windows_boot import RubyString, SCRIPT_SHA, dump, need

LABEL = b"Blue MapID M03 supervised boot guard"


def guard_source(helper, root, nonce, mode, expected_sha):
    digest = f'"{expected_sha}"' if expected_sha else "nil"
    return helper.rstrip() + f"""
begin
  root = "{root}"
  nonce = "{nonce}"
  # JoiPlay can rewrite the literal Dir.pwd. Resolve the real current directory.
  raise BlueM03ExplicitSaveRoot::Refused unless File.realpath(".") == root
  BlueM03ExplicitSaveRoot.preflight!(root, nonce)
  BlueM03ExplicitSaveRoot.slot!(root, nonce, mode: :{mode}, expected_sha: {digest})
  plugins = File.join(root, "Plugins")
  raise BlueM03ExplicitSaveRoot::Refused unless File.lstat(plugins).directory? &&
    File.realpath(plugins) == plugins && Dir.children(plugins).empty?
  ["Data/PluginScripts.rxdata", "Game.rgssad", "preload.rb"].each do |rel|
    begin
      File.lstat(File.join(root, rel))
      raise BlueM03ExplicitSaveRoot::Refused
    rescue Errno::ENOENT
      # Expected: no other script source or preload.
    end
  end
rescue BlueM03ExplicitSaveRoot::Refused, SystemCallError, ArgumentError
  warn "MAPID_M03_SUPERVISED_BOOT_REFUSED"
  exit(42)
end
""".encode("ascii")


def prepare(stock, helper, observer, nonce, boot, mode, expected_sha=None):
    need(sha256(stock).hexdigest() == SCRIPT_SHA and ID_PATTERN.fullmatch(nonce), "unverified source or nonce")
    inert, changes = assemble(stock, helper, observer, nonce, boot, mode, expected_sha, fixture_spawn=True)
    original, candidate = rows_(stock), rows_(inert)
    main = [i for i, row in enumerate(original) if row[1] == b"Main"]
    bound = [i for i, row in enumerate(candidate) if row[1] == b"SaveData"]
    need(changes == 4 and len(main) == len(bound) == 1, "unexpected stage assembly")
    mi, si = main[0], bound[0]
    need(zlib.decompress(candidate[mi][2]) == DISABLED_MAIN, "candidate already active")
    save = zlib.decompress(candidate[si][2])
    prefix = helper.rstrip() + b"\n\n"
    need(save.startswith(prefix) and all(row[1] != LABEL for row in candidate), "guard source ambiguous")
    save = save[len(prefix):]
    # The helper moves to the first section. SaveData retains its exact isolation binding.
    compile_check(save)
    candidate[si] = [*candidate[si][:2], RubyString(zlib.compress(save))]
    candidate[mi] = original[mi]
    root = f"/storage/emulated/0/Download/BlueMapIDM03-{nonce}"
    source = guard_source(helper, root, nonce, mode, expected_sha)
    compile_check(source)
    row = [max(r[0] for r in candidate) + 1, RubyString(LABEL), RubyString(zlib.compress(source))]
    image = b"\x04\x08" + dump([row] + candidate)
    need(rows_(image) == [row] + candidate, "supervised archive bytes changed")
    return image


def qa_check(stock):
    base = Path(__file__).parent
    helper = (base / "android_m03_explicit_save_root.rb").read_bytes()
    observer = (base / "android_m03_explicit_observer.rb").read_bytes()
    nonce = "c1" * 12
    for mode, boot, digest in (("new", "c2" * 12, None), ("continue", "c3" * 12, "f4" * 32)):
        rows = rows_(prepare(stock, helper, observer, nonce, boot, mode, digest))
        assert rows[0][1] == LABEL
        assert next(r for r in rows if r[1] == b"Main") == next(r for r in rows_(stock) if r[1] == b"Main")
        with TemporaryDirectory() as cwd:
            probe = subprocess.run(["ruby"], cwd=cwd, input=zlib.decompress(rows[0][2]), capture_output=True)
            assert probe.returncode == 42 and probe.stderr.strip() == b"MAPID_M03_SUPERVISED_BOOT_REFUSED"
            assert not list(Path(cwd).iterdir()) and not probe.stdout

    # Positive and negative paths exercise only the guard; no stock Main is evaluated.
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve() / f"BlueMapIDM03-{nonce}"
        root.mkdir()
        for name in ("Plugins", "Data", "M03-Evidence", "M03-Synthetic-Saves"):
            (root / name).mkdir()
        (root / "m03-profile-owner").write_text(nonce + "\n", encoding="ascii")
        receipt = root / "M03-Evidence/ui-preflight.txt"
        receipt.write_text(f"MAPID_M03_REAL_PATH_OK\nnonce={nonce}\nsave_writes=0\n", encoding="ascii")
        code = guard_source(helper, root.as_posix(), nonce, "new", None)

        def launch():
            return subprocess.run(["ruby"], cwd=root, input=code, capture_output=True)

        assert launch().returncode == 0 and not list((root / "M03-Synthetic-Saves").iterdir())
        for rel in ("Plugins/foreign.txt", "Data/PluginScripts.rxdata", "Game.rgssad", "preload.rb"):
            file = root / rel
            file.write_bytes(b"fixture")
            assert launch().returncode == 42
            file.unlink()
        receipt.unlink()
        assert launch().returncode == 42
    print("MAPID_M03_SUPERVISED_ARCHIVE_SOURCE_OK modes=2 wrong_root_and_alternate_scripts=refused exported=false native=false")


if __name__ == "__main__":
    qa_check(Path(sys.argv[1]).read_bytes())
