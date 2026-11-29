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
    copy = work / "KalosOnlyNativeLoad"
    shutil.copytree(game, copy)
    cfg = copy / "mkxp.json"
    namespace = "Kalos Anonymous Map Load CI"
    cfg.write_text(compiler_config(cfg.read_text(encoding="utf-8-sig"),namespace),encoding="utf8")
    assert save_namespace_valid(copy,namespace)
    write_compiler_ini(copy)
    target = copy / "Data/Scripts.rxdata"
    rows = Marshal(target.read_bytes()).read()
    main = next(row for row in rows if row[1] == b"Main")
    src = zlib.decompress(main[2]).decode("utf8")
    marker = "    Game.set_up_system"
    assert src.count(marker) == 1
    code = """    begin
      load "Data/kalos-anonymous-qa.rb"
      KalosDetachedMapsQA.run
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
    home = work / "kalos-anonymous-native-profile"
    home.mkdir()
    proof = drafts / "native-proof.txt"
    err = copy / "Data/kalos-anonymous-error.txt"
    env = {**os.environ,"APPDATA":str(home),"LOCALAPPDATA":str(home),"KALOS_NATIVE_DRAFTS":str(drafts)}
    for i in range(2):
        with (home/f"engine-{i}.log").open("wb") as log:
            try:
                result = subprocess.run([str(copy/"Game.exe"),"debug"],cwd=copy,env=env,
                                        stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=150)
                status = result.returncode
            except subprocess.TimeoutExpired:
                status = "timeout"
        if proof.exists() or err.exists():
            break
    if err.is_file():
        line = err.read_text("utf8",errors="replace").splitlines()[0]
        detail = re.findall(r"\b(?:LoadError|RuntimeError|NameError|NoMethodError|TypeError)\b|invalid native Kalos draft [A-Z]+",line)
        raise RuntimeError(f"Native detached map load failed: {detail[:3]}")
    expected = "KALOS_KA02_ANONYMOUS_NATIVE_LOAD_OK:3"
    assert status == 0 and proof.read_text("ascii") == expected
    print(expected,flush=True)


if __name__ == "__main__":
    product = Path.cwd()
    assert (product/"scripts/regions/qa_k04_migration.py").is_file()
    run(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve(strict=True))
