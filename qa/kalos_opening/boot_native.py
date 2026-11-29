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
    copy = work / ("KalosOnlyNativeLoad-" + os.getenv("KALOS_NATIVE_MODE","geometry"))
    shutil.copytree(game, copy)
    cfg = copy / "mkxp.json"
    namespace = "Kalos Anonymous Map Load CI"
    cfg.write_text(compiler_config(cfg.read_text(encoding="utf-8-sig"),namespace),encoding="utf8")
    assert save_namespace_valid(copy,namespace)
    write_compiler_ini(copy)
    mode = os.getenv("KALOS_NATIVE_MODE","geometry")
    assert mode in ("geometry","links")
    if mode == "links":
        from fixture_links import write_links
        write_links(copy, drafts)
    target = copy / "Data/Scripts.rxdata"
    rows = Marshal(target.read_bytes()).read()
    main = next(row for row in rows if row[1] == b"Main")
    src = zlib.decompress(main[2]).decode("utf8")
    marker = "    Game.set_up_system"
    assert src.count(marker) == 1
    code = """    begin
      File.open("Data/kalos-anonymous-stage.txt","w") { |f| f.puts("HOOK_ENTERED") }
      load "Data/kalos-anonymous-qa.rb"
      if ENV.fetch("KALOS_NATIVE_MODE","geometry")=="links"
        KalosDetachedMapsQA.run_links
      else
        KalosDetachedMapsQA.run
      end
    rescue Exception => e
      File.write("Data/kalos-anonymous-error.txt",e.full_message)
      exit! 1
    end
    exit
"""
    main[2] = RubyString(zlib.compress(src.replace(marker,code+marker).encode("utf8")))
    target.write_bytes(b"\x04\x08"+dump(rows))
    shutil.copyfile(Path(__file__).with_name("check_native.rb"),copy/"Data/kalos-anonymous-qa.rb")
    for item in (work/"world-source-mesa").rglob("*.dll"):
        if item.parent.name.lower()=="x64" and not (copy/item.name).exists():
            shutil.copyfile(item,copy/item.name)
    home = work / ("kalos-anonymous-native-profile-" + mode)
    home.mkdir()
    proof = drafts / ("native-proof.txt" if mode=="geometry" else "link-proof.txt")
    err = copy / "Data/kalos-anonymous-error.txt"
    env = {**os.environ,"APPDATA":str(home),"LOCALAPPDATA":str(home),"KALOS_NATIVE_DRAFTS":str(drafts)}
    stage = copy / "Data/kalos-anonymous-stage.txt"
    for i in range(2):
        with (home/f"engine-{i}.log").open("wb") as log:
            try:
                result = subprocess.run([str(copy/"Game.exe"),"debug"],cwd=copy,env=env,
                                        stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=75)
                status = result.returncode
            except subprocess.TimeoutExpired:
                status = "timeout"
        trace = stage.read_text("ascii").splitlines() if stage.is_file() else []
        recent = [x for x in trace if re.fullmatch(r"[A-Z0-9_]{1,60}",x)]
        log_text = (home/f"engine-{i}.log").read_text("utf8",errors="replace").casefold()
        clues = [x for x in ("script error","rgss","sdl","opengl","permission","unhandled","undefined",
                             "not found","stack trace","error opening") if x in log_text]
        print(f"Kalos {mode} engine attempt {i+1}: exit={status}; progress={recent}; categories={clues}",flush=True)
        if proof.exists() or err.exists() or stage.exists():
            break
    if err.is_file():
        diagnostic = err.read_text("utf8",errors="replace")[:16000]
        kind = re.findall(r"\((\w*Error|Errno::\w+)\)",diagnostic)
        frames = re.findall(r"(?:kalos-anonymous-qa|KantoNativeCheck|KantoK03ENativeCheck)\.rb:(\d+)",diagnostic)
        issue = re.findall(r"invalid native Kalos draft [A-Z]+|Kalos fixture: [A-Za-z0-9 _]{1,120}",diagnostic)
        raise RuntimeError(f"Native detached {mode} failed: {kind[:2]}, QA lines={frames[:5]}, {issue[:2]}")
    expected = ("KALOS_KA02_ANONYMOUS_NATIVE_LOAD_OK:3" if mode=="geometry"
                else "KALOS_KA02_FOUR_NATIVE_TRANSFERS_OK:4")
    if status != 0 or not proof.is_file() or proof.read_text("ascii") != expected:
        raise RuntimeError(f"Kalos {mode} did not finish: exit={status}; proof present={proof.is_file()}")
    print(expected,flush=True)
    if mode=="links":
        saved = drafts / "save-proof.txt"
        save_marker = "KALOS_KA02_THREE_FIXTURE_SAVES_REOPEN_OK:3"
        if not saved.is_file() or saved.read_text("ascii") != save_marker:
            raise RuntimeError("No confirmed native reopen receipt for all three fixture maps")
        print(save_marker,flush=True)


if __name__ == "__main__":
    product = Path.cwd()
    assert (product/"scripts/regions/qa_k04_migration.py").is_file()
    run(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve(strict=True))
