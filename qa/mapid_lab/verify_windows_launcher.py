"""W07b1: actual compiled launcher, compiled fixture child, no Pokémon gameplay claim."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile

from crash_recovery import file_bytes, is_dir, no_link
from windows_boot import need


NAME = "Blue-MapID-Lab"
OWNER = ".blue-mapid-lab-owner"
OWNER_BYTES = b"blue-mapid-lab-launcher-v1\n"
ORG = "Blue-MapID-Lab-W07b1"
APP = "QA-Synthetic-Fixture"
SLOT = "LabSynthetic.rxdata"
SLOT_BYTES = b"blue-mapid-lab fixture slot v1\n"
MARKER = "MAPID_W07B1_WINDOWS_SEPARATE_LAUNCHER_FIXTURE_OK"
LEGACY = "Blue-Story"
SELECTORS = ("BLUE_MAPID_LAB_INSTALL_DIR", "BLUE_MAPID_LAB_SAVE_DIR", "BLUE_MAPID_LAB_APP_DIR",
             "BLUE_MAPID_LAB_PARENT_PID", "BLUE_MAPID_LAB_RUNTIME_KIND")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def path_receipt(path):
    rows = file_bytes(path).decode("utf-8").splitlines()
    need(len(rows) == 6 and rows[0] in ("create", "reopen") and rows[1].isdigit() and rows[2].isdigit(),
         "invalid compiled fixture witness")
    return rows[0], int(rows[1]), int(rows[2]), *(Path(p) for p in rows[3:])


def process(exe, cwd, env, *args):
    with subprocess.Popen([str(exe), *args], cwd=cwd, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                          text=True, encoding="utf-8", errors="replace") as p:
        try:
            output, _ = p.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=10)
            raise
        return p.pid, p.returncode, output.strip()


def verify(install, receipt):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_TEMP"),
         "disposable hosted Windows only")
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    install, receipt = Path(install).resolve(strict=True), Path(receipt).absolute()
    need(install == runner/"w07b1-install"/NAME and install.parent.resolve(strict=True) == install.parent and
         is_dir(install) and receipt == runner/"mapid-w07b1.json" and not os.path.lexists(receipt),
         "unexpected isolated launcher paths")
    appbase, savebase = (Path(os.environ[key]).resolve(strict=True) for key in ("LOCALAPPDATA", "APPDATA"))
    apptop, savetop = appbase/ORG, savebase/ORG
    need(appbase != savebase and not os.path.lexists(apptop) and not os.path.lexists(savetop),
         "preexisting Lab namespaces refused")
    app, saves = apptop/APP/"App", savetop/APP
    launcher = install/(NAME+".exe")
    runtime = install/"runtime"/"Game.exe"
    launcher_data, runtime_data = file_bytes(launcher), file_bytes(runtime)
    need(all(b.startswith(b"MZ") and len(b) > 1024 for b in (launcher_data, runtime_data)) and
         launcher_data != runtime_data and file_bytes(install/OWNER) == OWNER_BYTES,
         "expected separately compiled Windows executables and Lab package marker")
    env = {k:v for k,v in os.environ.items() if k not in SELECTORS and
           not any(s in k.upper() for s in ("TOKEN", "SECRET", "PASSWORD"))}
    with tempfile.TemporaryDirectory(prefix="w07b1-negative-", dir=runner) as name:
        mixed = Path(name)/LEGACY
        mixed.mkdir()
        sentinel = mixed/"Game.rxdata"
        sentinel.write_bytes(b"untouched foreign fixture bytes\x00"+secrets.token_bytes(16))
        original = file_bytes(sentinel)
        outcome = {}

        def expect_refusal(label, exe=launcher, overrides=None, args=(), expected=""):
            _, status, output = process(exe, mixed, {**env, **(overrides or {})}, *args)
            need(status == 17 and output.startswith("BLUE_MAPID_LAB_REFUSED:") and expected in output and
                 file_bytes(sentinel) == original, f"{label} did not safely refuse: {status} {output}")
            outcome[label] = "refused"

        expect_refusal("arguments_cannot_select_save", args=("--save-dir", str(mixed)), expected="no paths")
        expect_refusal("environment_cannot_select_save", overrides={"BLUE_MAPID_LAB_SAVE_DIR": str(mixed)},
                       expected="caller attempted")
        expect_refusal("environment_cannot_spoof_roaming", overrides={"APPDATA": str(mixed)},
                       expected="mixed Windows profile")
        fake = mixed/launcher.name
        shutil.copyfile(launcher, fake)
        expect_refusal("legacy_install_name", exe=fake, expected="wrong Lab install folder")
        _, status, output = process(runtime, mixed, env)
        need(status == 18 and output.startswith("BLUE_MAPID_LAB_FIXTURE_REFUSED:"), "direct fixture startup unexpectedly accepted")
        outcome["direct_runtime"] = "refused"
        need(not os.path.lexists(apptop) and not os.path.lexists(savetop), "preflight refusal created Lab roots")

        saves.mkdir(parents=True)
        conflict = saves/"Foreign.rxdata"
        conflict.write_bytes(original)
        try:
            expect_refusal("unowned_save_directory", expected="no Lab owner")
            need(file_bytes(conflict) == original and not os.path.lexists(apptop), "unowned directory was modified")
        finally:
            need(set(saves.iterdir()) == {conflict} and file_bytes(conflict) == original,
                 "synthetic control folder changed unexpectedly")
            conflict.unlink()
            saves.rmdir()
            savetop.rmdir()

        saves.parent.mkdir(parents=True)
        cmd = [os.environ["COMSPEC"], "/d", "/c", "mklink", "/J", str(saves), str(mixed)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            need(saves.is_dir() and not no_link(saves), "negative control is not a junction")
            expect_refusal("junction_to_legacy", expected="redirected Lab path")
        finally:
            need(saves.is_dir() and not no_link(saves), "junction was unexpectedly modified")
            os.rmdir(saves)  # removes only the junction this test itself created
            savetop.rmdir()

        records = []
        for phase in ("create", "reopen"):
            pid, status, output = process(launcher, mixed, env)
            need(status == 0 and output == "BLUE_MAPID_LAB_COMPILED_FIXTURE:"+phase,
                 f"normal zero-argument launcher {phase} failed: {status} {output}")
            run_type, parent, child, install_w, app_w, save_w = path_receipt(app/f"fixture-{pid}.txt")
            need((run_type, parent, install_w, app_w, save_w) == (phase, pid, install, app, saves) and
                 child != pid and tuple((file_bytes(p/OWNER) for p in (install, app, saves))) == (OWNER_BYTES,)*3,
                 "wrong independent executable identity or root selection")
            need(file_bytes(saves/SLOT) == SLOT_BYTES and file_bytes(sentinel) == original,
                 "normal launch did not preserve Lab and unrelated bytes")
            records.append({"phase": phase, "launcher_pid": pid, "child_pid": child, "save_sha256": sha(SLOT_BYTES)})
        need(len({r[k] for r in records for k in ("launcher_pid","child_pid")}) == 4, "processes were not distinct")
        need({p.name for p in saves.iterdir()} == {OWNER, SLOT}, "unexpected fixture save side effects")

    report = {
        "marker": MARKER, "revision": os.environ["GITHUB_SHA"], "launcher_sha256": sha(launcher_data),
        "compiled_fixture_child_sha256": sha(runtime_data), "runs": records, "refusals": outcome,
        "launch": "Blue-MapID-Lab.exe, no arguments, unrelated CWD; fixed package-relative child",
        "isolated_roots": {"install": f"runner-temp/w07b1-install/{NAME}",
                           "app": f"Windows LocalAppData/{ORG}/{APP}/App",
                           "save": f"Windows RoamingAppData/{ORG}/{APP}"},
        "scope": "launcher identity, normal path resolution, compiled fixture create/reopen and mixed-path refusal only",
        "not_proved": "stock donor title/engine path or native Pokemon save; no installer/release/binary artifact",
    }
    with receipt.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(MARKER)


if __name__ == "__main__":
    need(len(sys.argv) == 3, "expected only hosted fixture install and receipt")
    verify(*sys.argv[1:])
