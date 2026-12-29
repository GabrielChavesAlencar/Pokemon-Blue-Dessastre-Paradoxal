"""Open the anonymous map files with the actual engine in a disposable profile."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zlib

from scripts.android.source_update import compiler_config, write_compiler_ini
from qa_k04_migration import save_namespace_valid
from prepare_restore import Marshal, RubyString, dump


def run(game, drafts):
    work = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    assert os.environ.get("GITHUB_ACTIONS") == "true"
    assert game.parent == drafts.parent == work
    copy = work / "KalosOnlyNativeLoad-links"
    shutil.copytree(game, copy)
    cfg = copy / "mkxp.json"
    namespace = "Kalos Anonymous Map Load CI"
    cfg.write_text(compiler_config(cfg.read_text(encoding="utf-8-sig"),namespace),encoding="utf8")
    assert save_namespace_valid(copy,namespace)
    write_compiler_ini(copy)
    from fixture_links import write_links
    original_map_files = {p.name for p in (game/"Data").glob("Map*.rxdata")}
    from hashlib import sha256
    baseline = {name: sha256((game/"Data"/name).read_bytes()).digest() for name in original_map_files}
    assert all(sha256((game/"Data"/name).read_bytes()).digest()==digest for name,digest in baseline.items())
    assert all(sha256((copy/"Data"/name).read_bytes()).digest()==digest
               for name,digest in baseline.items() if name!="MapInfos.rxdata")
    target = copy / "Data/Scripts.rxdata"
    rows = Marshal(target.read_bytes()).read()
    main = next(row for row in rows if row[1] == b"Main")
    src = zlib.decompress(main[2]).decode("utf8")
    marker = "    Game.set_up_system"
    assert src.count(marker) == 1
    code = """    begin
      File.open("Data/kalos-anonymous-stage.txt","w") { |f| f.puts("HOOK_ENTERED") }
      load "Data/kalos-anonymous-qa.rb"
      mode = ENV.fetch("KALOS_SHADOW_MODE")
      KalosLegacyNativeQA.run(mode)
      if mode == "after"
        KalosDetachedMapsQA.run
        File.open("Data/kalos-anonymous-stage.txt","a") { |f| f.puts("GEOMETRY_READY") }
        KalosDetachedMapsQA.run_links(false)
      end
    rescue Exception => e
      File.write("Data/kalos-anonymous-error.txt",e.full_message)
      exit! 1
    end
    exit
"""
    sentinel = 'File.write("Data/kalos-main-entered.txt","MAIN_ENTERED")\n'
    patched = sentinel + src.replace(marker,code+marker)
    main[2] = RubyString(zlib.compress(patched.encode("utf8")))
    target.write_bytes(b"\x04\x08"+dump(rows))
    assert zlib.decompress(next(row[2] for row in Marshal(target.read_bytes()).read()
                                if row[1] == b"Main")).decode("utf8") == patched
    shutil.copyfile(Path(__file__).with_name("check_native.rb"),copy/"Data/kalos-anonymous-qa.rb")
    for item in (work/"world-source-mesa").rglob("*.dll"):
        if item.parent.name.lower()=="x64" and not (copy/item.name).exists():
            shutil.copyfile(item,copy/item.name)
    baseline_marker = drafts / "shadow-before.txt"
    boot(copy, drafts, work, "before", baseline_marker)
    assert baseline_marker.read_text("ascii") == "KALOS_SHADOW_BASELINE_NATIVE_SAVES_OK:3"
    print(baseline_marker.read_text("ascii"), flush=True)
    old_saves = {drafts/f"{region}.{ext}" for region in ("KANTO","HOENN","DECADES")
                 for ext in ("save","expected")}
    hashes = {p:sha256(p.read_bytes()).digest() for p in old_saves}
    write_links(copy, drafts)
    assert all(sha256((game/"Data"/name).read_bytes()).digest()==digest for name,digest in baseline.items())
    assert all(sha256((copy/"Data"/name).read_bytes()).digest()==digest
               for name,digest in baseline.items() if name!="MapInfos.rxdata")
    assert (copy/"Data/MapInfos.rxdata").read_bytes()==(work/"kalos-unpublished-overlay/MapInfos.rxdata").read_bytes()
    boot(copy, drafts, work, "after", drafts / "link-proof.txt")
    assert all(sha256(p.read_bytes()).digest()==digest for p,digest in hashes.items())
    for file, expected in (
        ("shadow-after.txt","KALOS_SHADOW_PRIOR_NATIVE_SAVES_OK:3"),
        ("native-proof.txt","KALOS_KA02_ANONYMOUS_NATIVE_LOAD_OK:3"),
        ("link-proof.txt","KALOS_PILOT_FOUR_NATIVE_TRANSFERS_OK:4"),
        ("save-proof.txt","KALOS_PILOT_THREE_NEW_SAVES_REOPEN_OK:3"),
    ):
        receipt = drafts / file
        if not receipt.is_file() or receipt.read_text("ascii") != expected:
            raise RuntimeError(f"No confirmed native receipt for {file}")
        print(expected,flush=True)



def boot(copy, drafts, work, mode, proof):
    err = copy / "Data/kalos-anonymous-error.txt"
    stage = copy / "Data/kalos-anonymous-stage.txt"
    entered = copy / "Data/kalos-main-entered.txt"
    assert (copy/"opengl32.dll").is_file(), "No Mesa-compatible OpenGL DLL in disposable runtime"
    for i in range(2):
        stage.unlink(missing_ok=True)
        entered.unlink(missing_ok=True)
        home = work / f"kalos-shadow-profile-{mode}-{i+1}"
        home.mkdir()
        env = {**os.environ,"APPDATA":str(home),"LOCALAPPDATA":str(home),
               "KALOS_NATIVE_DRAFTS":str(drafts),"KALOS_SHADOW_MODE":mode}
        with (home/"engine.log").open("wb") as log:
            try:
                result = subprocess.run([str(copy/"Game.exe"),"debug"],cwd=copy,env=env,
                                        stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=(135 if mode=="after" else 90))
                status = result.returncode
            except subprocess.TimeoutExpired:
                status = "timeout"
        trace = stage.read_text("ascii").splitlines() if stage.is_file() else []
        recent = [x for x in trace if re.fullmatch(r"[A-Z0-9_]{1,60}",x)]
        evidence = [home/"engine.log", copy/"errorlog.txt", copy/"mkxp.log"]
        log_text = "\n".join(p.read_bytes()[-65536:].decode("utf8","replace") for p in evidence if p.is_file()).casefold()
        clues = [x for x in ("script error","rgss","sdl","opengl","permission","unhandled","undefined",
                             "not found","stack trace","error opening") if x in log_text]
        print(f"Kalos {mode} engine attempt {i+1}: exit={status}; main_entered={entered.is_file()}; progress={recent}; categories={clues}",flush=True)
        if proof.exists() or err.exists() or stage.exists():
            break
    if err.is_file():
        diagnostic = err.read_text("utf8",errors="replace")[:16000]
        kind = re.findall(r"\((\w*Error|Errno::\w+)\)",diagnostic)
        frames = re.findall(r"(?:kalos-anonymous-qa|KantoNativeCheck|KantoK03ENativeCheck)\.rb:(\d+)",diagnostic)
        issue = re.findall(r"invalid native Kalos draft [A-Z]+|Kalos fixture: [A-Za-z0-9 _]{1,120}",diagnostic)
        methods = re.findall(r"undefined method [`']?([A-Za-z_][A-Za-z0-9_?!]{0,60})", diagnostic)
        raise RuntimeError(f"Native detached fixture failed: {kind[:2]}, methods={methods[:3]}, QA lines={frames[:5]}, {issue[:2]}")
    if status != 0 or not proof.is_file():
        raise RuntimeError(f"Kalos fixture did not finish: exit={status}; proof present={proof.is_file()}")

if __name__ == "__main__":
    product = Path.cwd()
    assert (product/"scripts/regions/qa_k04_migration.py").is_file()
    run(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve(strict=True))
