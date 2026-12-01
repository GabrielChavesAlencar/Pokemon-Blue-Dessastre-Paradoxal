"""Run the #446-style native check only on a fresh hosted Windows fixture."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zlib

from scripts.android.source_update import compiler_config, write_compiler_ini
from qa_k04_migration import save_namespace_valid
from prepare_restore import Marshal, RubyString, dump

MARKER = "KALOS_R17_TWO_NATIVE_DRY_TRANSFERS_OK:2"


def run(base, overlay):
    if (os.name != "nt" or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise ValueError("Native test requires an isolated hosted Windows runner")
    work = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base, overlay = base.resolve(strict=True), overlay.resolve(strict=True)
    assert base.parent == overlay.parent == work and overlay.name == "kalos-r17-dry-overlay"
    copy = work / "KalosR17DryOnly-throwaway"
    assert not copy.exists()
    before = {p.name: sha256(p.read_bytes()).digest() for p in (base/"Data").glob("Map*.rxdata")}
    shutil.copytree(base, copy)
    for name in ("Map297.rxdata", "Map298.rxdata"):
        assert not (copy/"Data"/name).exists()
        shutil.copyfile(overlay/name, copy/"Data"/name)
    shutil.copyfile(overlay/"MapInfos.rxdata", copy/"Data/MapInfos.rxdata")
    assert all(sha256((copy/"Data"/n).read_bytes()).digest()==h for n,h in before.items() if n!="MapInfos.rxdata")
    cfg = copy/"mkxp.json"
    namespace = "Kalos Dry R17 CI Fixture"
    cfg.write_text(compiler_config(cfg.read_text(encoding="utf-8-sig"), namespace), encoding="utf8")
    assert save_namespace_valid(copy, namespace)
    write_compiler_ini(copy)
    target = copy/"Data/Scripts.rxdata"
    rows = Marshal(target.read_bytes()).read()
    main = next(row for row in rows if row[1] == b"Main")
    source = zlib.decompress(main[2]).decode("utf8")
    marker = "    Game.set_up_system"
    assert source.count(marker) == 1
    branch = r"""    begin
      load "Data/kalos-r17-dry-qa.rb"
      KalosR17DryWindowsProof.run
    rescue Exception => e
      File.write("Data/kalos-r17-dry-error.txt", e.class.to_s + ":" + e.message[0, 500] + "\n" + (e.backtrace || []).join("\n"))
      exit! 1
    end
    exit
"""
    main[2] = RubyString(zlib.compress(source.replace(marker, branch + marker).encode("utf8")))
    target.write_bytes(b"\x04\x08" + dump(rows))
    shutil.copyfile(Path(__file__).with_name("check_dry_route.rb"), copy/"Data/kalos-r17-dry-qa.rb")
    for item in (work/"world-source-mesa").rglob("*.dll"):
        if item.parent.name.lower()=="x64" and not (copy/item.name).exists():
            shutil.copyfile(item,copy/item.name)
    assert (copy/"opengl32.dll").is_file()
    for attempt in (1, 2):
        profile = work / f"kalos-r17-dry-profile-{attempt}"
        profile.mkdir()
        env = {**os.environ, "APPDATA": str(profile), "LOCALAPPDATA": str(profile),
               "KALOS_R17_DRY_OVERLAY": str(overlay)}
        with (profile/"engine.txt").open("wb") as log:
            try:
                result = subprocess.run([str(copy/"Game.exe"), "debug"], cwd=copy, env=env,
                                        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, timeout=120)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = -1
        proof = overlay/"native-proof.txt"
        err = copy/"Data/kalos-r17-dry-error.txt"
        print(f"Native dry fixture attempt {attempt}: exit={code}; proof={proof.exists()}; error={err.exists()}", flush=True)
        if err.exists():
            print(err.read_text(encoding="utf-8", errors="replace")[:4500], flush=True)
            raise RuntimeError("Native proof aborted inside the isolated runtime")
        if code == 0 and proof.is_file() and proof.read_text("ascii") == MARKER:
            assert all(sha256((base/"Data"/n).read_bytes()).digest()==h for n,h in before.items())
            print(MARKER, flush=True)
            return
    raise RuntimeError("No accepted R17 native movement receipt")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
