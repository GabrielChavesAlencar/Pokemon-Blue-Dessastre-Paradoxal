"""Drive the packaged no-argument launcher twice on hosted Windows."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

from crash_recovery import file_bytes, is_dir, no_link
from stage_windows_native_launcher import APP, MARKER, ORG
from verify_windows_launcher import NAME, OWNER, OWNER_BYTES, SELECTORS, sha
from windows_boot import DONOR, SCRIPT_SHA, need


SLOT = "File A.rxdata"


def execute(launcher, cwd, env, log, args=(), timeout=150):
    with log.open("xb") as capture:
        child = subprocess.Popen([str(launcher), *args], cwd=cwd, env=env, stdout=capture,
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        try:
            rc = child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=10)
            raise RuntimeError("normal Lab startup/title did not complete; hosted GUI closed by runner")
    out = log.read_text(errors="replace")[-4_000:]
    return child.pid, rc, out.strip()


def verify(root, receipt):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_TEMP"),
         "W07b2 requires isolated hosted Windows")
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    install, receipt = root.resolve(strict=True), receipt.absolute()
    need(install == runner/"w07b2-install"/NAME and receipt == runner/"mapid-w07b2.json" and
         is_dir(install) and not os.path.lexists(receipt), "unexpected W07b2 paths")
    library, roaming = (Path(os.environ[k]).resolve(strict=True) for k in ("LOCALAPPDATA","APPDATA"))
    save, app = roaming/ORG/APP, library/ORG/APP/"App"
    need(library != roaming and not os.path.lexists(roaming/ORG) and not os.path.lexists(library/ORG),
         "preexisting native Lab namespace refused")
    stage = json.loads(file_bytes(install/"native-stage.json"))
    exe = install/(NAME+".exe")
    game = install/"runtime"
    scripts = game/"Data"/"Scripts.rxdata"
    binary = game/"Game.exe"
    native_hash, exe_hash = sha(file_bytes(binary)), sha(file_bytes(exe))
    need(native_hash != exe_hash and native_hash == stage["runtime"] and
         sha(file_bytes(scripts)) == stage["unchanged_native_scripts"] == SCRIPT_SHA and
         sha(file_bytes(game/"mkxp.json")) == stage["configuration"] and
         sha(file_bytes(game/"BlueMapIDObserver.rb")) == stage["observer"] and
         file_bytes(install/OWNER) == OWNER_BYTES, "not the pinned normal runtime package")
    env = {k:v for k,v in os.environ.items() if k not in SELECTORS and not any(
        label in k.upper() for label in ("TOKEN", "SECRET", "PASSWORD"))}
    env.update(GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    records, controls = [], {}
    with tempfile.TemporaryDirectory(prefix="w07b2-controls-", dir=runner) as temp:
        lab = Path(temp)
        wrong = lab/"Blue-Story"
        wrong.mkdir()
        sent = wrong/"Game.rxdata"
        unrelated = b"synthetic different-app data; must not be opened\x00" + secrets.token_bytes(16)
        sent.write_bytes(unrelated)
        for i, (key, corrupt, reason) in enumerate((
            ("requested_save_directory",{"BLUE_MAPID_LAB_SAVE_DIR":str(wrong)},"caller attempted"),
            ("spoofed_roaming_account",{"APPDATA":str(wrong)},"mixed Windows profile"),
        )):
            _,rc,out = execute(exe, wrong, {**env,**corrupt}, lab/f"reject-{i}.log", timeout=30)
            need(rc==17 and out.startswith("BLUE_MAPID_LAB_REFUSED:") and reason in out and
                 file_bytes(sent)==unrelated and not os.path.lexists(roaming/ORG) and
                 not os.path.lexists(library/ORG), f"mixed startup not refused safely: {out}")
            controls[key] = "refused before creating Lab roots"
        first_bytes = None
        for phase in ("create","reopen"):
            parent,rc,out = execute(exe, wrong, env, lab/f"{phase}.log")
            witness = app/f"native-{parent}.txt"
            need(rc == 0 and witness.is_file(), f"normal {phase} did not reach native field: {rc}: {out}")
            pieces = file_bytes(witness).decode("utf-8").splitlines()
            need(len(pieces)==10 and pieces[0]==phase and pieces[1]==str(parent) and
                 int(pieces[2])!=parent and Path(pieces[3]).resolve(strict=True)==save and
                 Path(pieces[4]).resolve(strict=True)==save and pieces[5]==SLOT and
                 int(pieces[6])>0 and int(pieces[9])==731, "incorrect native launch provenance or state")
            need(all(file_bytes(p/OWNER) == OWNER_BYTES for p in (app,save)), "native startup lost owned roots")
            data = file_bytes(save/SLOT)
            need(data.startswith(b"\x04\x08") and len(data)>100 and file_bytes(sent)==unrelated,
                 "native save or unrelated fixture bytes failed")
            if phase=="create":
                first_bytes = data
            else:
                need(data==first_bytes and list(map(int,pieces[6:9]))==records[0]["map_xy"],
                     "normal Continue did not retain location and exact slot bytes")
            need(all(no_link(p) for p in save.iterdir()) and
                 {p.name for p in save.iterdir() if p.suffix==".rxdata"}=={SLOT},
                 "native save had additional or redirected slots")
            records.append({"phase":phase,"launcher_pid":parent,"native_pid":int(pieces[2]),
                            "map_xy":list(map(int,pieces[6:9])),"money":731,"sha256":sha(data)})
    need(len({r[k] for r in records for k in ("launcher_pid","native_pid")}) == 4 and
         sha(file_bytes(scripts)) == SCRIPT_SHA and sha(file_bytes(binary)) == native_hash,
         "distinct launcher/native processes or unmodified Main not proved")
    report = {
        "marker": MARKER, "revision": os.environ["GITHUB_SHA"], "donor": DONOR,
        "windows_launcher_sha256": exe_hash, "native_engine_sha256": native_hash,
        "unchanged_native_scripts": SCRIPT_SHA, "mkxp_configuration_sha256": stage["configuration"],
        "official_app_identity": {"org":ORG, "app":APP, "save_slot":SLOT},
        "runs": records, "controls": controls,
        "scope": "real donor engine startup in newly reserved hosted Windows Lab AppData namespace",
        "observer": "uses stock title/load menus and native Game.save; confirms two inputs only, no save/path/boot overrides",
        "limits": "diagnostic stock donor initial map, no real or legacy save, not a shipped installer or publication",
    }
    with receipt.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(MARKER)


if __name__=="__main__":
    need(len(sys.argv)==3,"expected W07b2 installed Lab root and receipt")
    verify(*(Path(x) for x in sys.argv[1:]))
