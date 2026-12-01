"""Drive the packaged no-argument launcher twice on hosted Windows."""
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile
import time

from crash_recovery import file_bytes, is_dir, no_link
from stage_windows_native_launcher import APP, INTRO_ASSETS, MARKER, ORG
from migration import atomic
from verify_windows_launcher import NAME, OWNER, OWNER_BYTES, SELECTORS, sha
from windows_boot import DONOR, SCRIPT_SHA, need
from windows_owned_job import OwnedWindowsJob, windows_for


SLOT = "File A.rxdata"


TRACE_LABELS = frozenset({
    "observer_active", "native_preload", "native_observer_ready", "stock_main", "stock_system", "stock_intro",
    "title", "title_confirm", "stock_load_screen", "load_menu", "menu_confirm",
    "game_create", "game_reopen", "native_field_create", "native_field_reopen",
    "native_root_mismatch", "native_observer_guard_failed", "intro_initialize",
    "intro_splash", "title_rendering", "intro_transition_wrapper_call",
    "intro_transition_wrapper_return", "intro_transition_c_call", "intro_transition_c_return",
    "stock_modal_api_enter", "stock_modal_api_return", "intro_source_transition",
    "intro_source_event_allocate", "intro_source_event_main", "intro_source_freeze",
    "intro_event_new_enter", "intro_event_new_return",
})
ERROR_CUES = (
    "script error", "syntaxerror", "runtimeerror", "typeerror", "nameerror",
    "no such file", "unowned lab root", "different app identity",
    "path differs", "thread error", "dll", "compiler", "loaderror",
)


def trace_label(app, pid):
    p = app/f"trace-{pid}.txt"
    if not p.is_file():
        return "no observer trace"
    if not no_link(p) or p.stat().st_size > 100:
        return "unrecognized observer trace"
    text = file_bytes(p).decode("ascii", errors="replace").strip()
    return text if text in TRACE_LABELS else "unrecognized observer trace"


FAULT_SCHEMA = re.compile(
    r"(?P<exception>[A-Za-z_][A-Za-z_:]{0,30})\|(?P<section>other|[0-9]{1,4})\|"
    r"(?P<line>[0-9]{1,5})\|(?P<method>[A-Za-z_][A-Za-z_?=]{0,29})\|"
    r"(?P<cue>argument_count|undefined_method|undefined_constant|file_not_found|"
    r"asset_decode|audio|graphics|unexpected_value|unclassified)\|"
    r"(?P<asset>none|(?:splash[12]|title_background|title_prompt|title_audio)"
    r"(?:\+(?:splash[12]|title_background|title_prompt|title_audio))*)"
)


def native_faults(app, pid):
    p = app/f"fault-{pid}.txt"
    if not p.is_file() or not no_link(p) or p.stat().st_size > 3_000:
        return []
    lines = file_bytes(p).decode("ascii", errors="replace").splitlines()
    result = []
    for line in lines[:10]:
        m = FAULT_SCHEMA.fullmatch(line)
        if m:
            result.append(m.groupdict())
    return result


def diagnostics(out, stage, snapshot, faults, phase, report=None, control=None):
    known = {
        "phase": phase, "observer_trace": stage, "owned_windows": snapshot, "native_exceptions": faults,
        "diagnostic_stderr_cues": [s for s in ERROR_CUES if s in out.lower()],
    }
    if control is not None:
        known["observer_free_stock_control"] = control
    if report is not None and not os.path.lexists(report):
        with report.open("x", encoding="utf-8") as f:
            json.dump(known, f, indent=2)
            f.write("\n")
    return json.dumps(known, ensure_ascii=True, separators=(",", ":"))


class NativeStall(RuntimeError):
    def __init__(self, reason, output, observer_stage, snapshot, faults, phase):
        super().__init__(reason)
        self.output = output
        self.observer_stage = observer_stage
        self.snapshot = snapshot
        self.faults = faults
        self.phase = phase


def native_dialogs(snapshots):
    return {fingerprint for d in snapshots if d["type"] == "dialog"
            for fingerprint in d.get("body_fingerprints", [])}


def stock_control(game, config_hash, env, roaming, observed, scratch):
    """One failure-only vendor control, not a way to pass the native gate.

    Native Game.exe, same install/CWD/renderer and vanilla Main, but no preload
    observer; app alias points at a second fresh native runner Lab namespace.
    No buttons are sent and no save is read or created by the verifier.
    """
    fresh_alias = "QA-Native-Stock-Control"
    target = roaming/ORG/fresh_alias
    config = game/"mkxp.json"
    original = file_bytes(config)
    need(sha(original) == config_hash and is_dir(roaming/ORG) and
         not os.path.lexists(target), "stock comparison must start in a fresh Lab app namespace")
    app_key = f'"dataPathApp": "{APP}",'.encode("ascii")
    probe_key = re.compile(rb'^    "preloadScript": \["BlueMapIDObserver\.rb"\],\r?\n', re.M)
    need(original.count(app_key) == 1, "could not verify exact Lab application setting")
    control = original.replace(app_key, f'"dataPathApp": "{fresh_alias}",'.encode("ascii"), 1)
    control, removed = probe_key.subn(b"",control)
    need(removed == 1, "could not verify exact Lab observer setting")
    result = {"app_alias": fresh_alias, "observer": False, "timeout_seconds": 20,
              "same_vendor_engine_and_working_directory": True,
              "comparison_scope": "passive window/owned dialog only, not title selection or gameplay",
              "owned_windows": [], "milliseconds_to_first_dialog": None, "process_exit": None}
    all_windows, first_modal = set(), None
    atomic(config, control)
    try:
        with (scratch/"stock-control.log").open("xb") as log, OwnedWindowsJob() as job:
            pid=job.start(game/"Game.exe", game, env, log, ())
            started=time.monotonic()
            while True:
                status=job.poll(300)
                for row in windows_for(job.pids()):
                    key=json.dumps(row, sort_keys=True)
                    if key not in all_windows:
                        all_windows.add(key)
                        result["owned_windows"].append(row)
                    if row["type"]=="dialog" and first_modal is None:
                        first_modal=time.monotonic()
                        result["milliseconds_to_first_dialog"]=round(1000*(first_modal-started))
                now=time.monotonic()
                if status is not None:
                    result["process_exit"]=status
                    if job.pids():
                        job.stop()
                    break
                if now-started>=20 or (first_modal is not None and now-first_modal>=2):
                    job.stop()
                    break
        fingerprints=native_dialogs(result["owned_windows"])
        result["same_dialog_fingerprint_as_launcher"]=bool(fingerprints & native_dialogs(observed))
        result["dialog_seen_without_observer"]=any(w["type"]=="dialog" for w in result["owned_windows"])
        # No attempt to launch again inside an existing namespace, touch any
        # legacy root, write to the native slot, or manufacture field success.
    finally:
        need(file_bytes(config)==control, "unexpected config change; no overwrite")
        atomic(config,original)
    return result

def execute(launcher, cwd, env, log, *, app, phase, failure_receipt, args=(), timeout=150):
    deadline = time.monotonic()+timeout
    next_snapshot = 0
    modal_seen_at = None
    observation, snapshot, error = "no observer trace", [], None
    sampled = set()
    with log.open("xb") as capture, OwnedWindowsJob() as job:
        pid = job.start(launcher, cwd, env, capture, args)
        while True:
            rc = job.poll(100)
            now = time.monotonic()
            observation = trace_label(app, pid)
            if rc is not None:
                grace = time.monotonic()+1
                while job.pids() and time.monotonic() < grace:
                    time.sleep(.025)
                if job.pids():
                    error = "launcher exited while its owned runtime was still live"
                    job.stop()
                break
            if now >= next_snapshot:
                visible = windows_for(job.pids())
                for row in visible:
                    if row["type"] == "dialog" and modal_seen_at is None:
                        modal_seen_at = now
                    tag = json.dumps(row, sort_keys=True)
                    if tag not in sampled:
                        sampled.add(tag)
                        snapshot.append(row)
                next_snapshot = now+.7
            if modal_seen_at is not None and now-modal_seen_at >= 7 and phase in ("create","reopen"):
                # A persistent dialog was sampled repeatedly. It is not a title
                # selection; do not click OK or treat it as a positive witness.
                if any(w["type"] == "dialog" for w in windows_for(job.pids())):
                    job.stop()
                    error = "native startup blocked by a persistent dialog; exact launcher and descendant job reaped"
                    break
            if now >= deadline:
                job.stop()
                error = "native startup/title timed out; exact launcher and descendant job reaped"
                break
    out = log.read_text(encoding="utf-8", errors="replace")[-8_000:]
    faults = native_faults(app, pid)
    if error:
        if phase in ("create","reopen"):
            raise NativeStall(error,out,observation,snapshot,faults,phase)
        raise RuntimeError(error+"; "+diagnostics(out, observation, snapshot, faults, phase, failure_receipt))
    return pid, rc, out.strip(), observation, snapshot, faults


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
         stage["verified_stock_intro_assets"] == INTRO_ASSETS and
         file_bytes(install/OWNER) == OWNER_BYTES, "not the pinned normal runtime package")
    env = {k:v for k,v in os.environ.items() if k not in SELECTORS and not any(
        label in k.upper() for label in ("TOKEN", "SECRET", "PASSWORD"))}
    env.update(GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    records, controls = [], {}
    failure_receipt = runner/"mapid-w07b2-diagnostic.json"
    need(not os.path.lexists(failure_receipt), "diagnostic receipt already exists")
    # Its own Windows hosted runner retires this scratch. A recursive cleanup
    # must never mask the real runtime failure or follow a redirected leaf.
    lab = Path(tempfile.mkdtemp(prefix="w07b2-controls-", dir=runner))
    wrong = lab/"Blue-Story"
    wrong.mkdir()
    sent = wrong/"Game.rxdata"
    unrelated = b"synthetic different-app data; must not be opened\x00" + secrets.token_bytes(16)
    sent.write_bytes(unrelated)
    for i, (key, corrupt, reason) in enumerate((
        ("requested_save_directory",{"BLUE_MAPID_LAB_SAVE_DIR":str(wrong)},"caller attempted"),
        ("spoofed_roaming_account",{"APPDATA":str(wrong)},"mixed Windows profile"),
    )):
        _,rc,out,_,_,_ = execute(exe, wrong, {**env,**corrupt}, lab/f"reject-{i}.log", timeout=30,
                               app=app, phase=key, failure_receipt=failure_receipt)
        need(rc==17 and out.startswith("BLUE_MAPID_LAB_REFUSED:") and reason in out and
             file_bytes(sent)==unrelated and not os.path.lexists(roaming/ORG) and
             not os.path.lexists(library/ORG), f"mixed startup not refused safely: {out}")
        controls[key] = "refused before creating Lab roots"
    first_bytes = None
    for phase in ("create","reopen"):
        try:
            parent,rc,out,observation,snapshot,faults = execute(exe, wrong, env, lab/f"{phase}.log",
                                                          app=app, phase=phase, failure_receipt=failure_receipt)
        except NativeStall as exc:
            comparison = None
            if phase == "create" and any(w["type"]=="dialog" for w in exc.snapshot):
                try:
                    comparison = stock_control(game, stage["configuration"], env, roaming, exc.snapshot, lab)
                except (ValueError, RuntimeError, OSError):
                    comparison = {"result":"observer-free comparison unavailable or failed its isolation guard"}
            detail=diagnostics(exc.output,exc.observer_stage,exc.snapshot,exc.faults,phase,failure_receipt,comparison)
            raise RuntimeError(str(exc)+"; "+detail) from None
        witness = app/f"native-{parent}.txt"
        if rc != 0 or not witness.is_file():
            detail = diagnostics(out, observation, snapshot, faults, phase, failure_receipt)
            raise RuntimeError(f"normal {phase} did not reach native field (status={rc}): {detail}")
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
        "verified_stock_intro_assets": list(INTRO_ASSETS),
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
