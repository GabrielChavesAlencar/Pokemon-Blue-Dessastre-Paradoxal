"""Read-only field observer / real keyboard driver for hosted physical Elm QA."""
from hashlib import sha256
import os
from pathlib import Path
import secrets
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mapid_windows import deployment as d
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from kanto_native_opening import Opening
from kanto_reindexed_continue import physical_space
from windows_owned_job import OwnedWindowsJob, windows_for

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REF = "refs/heads/qa/mapid-physical-starters"
MARKER = "MAPID_JOHTO_PHYSICAL_START_NATIVE_OK"
SELECTION_LABELS = "Decades,Kanto,Johto,Hoenn,Sinnoh,default=0"
SAVE_DIR = Path("Blue MapID Lab") / "Windows Isolado"


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    entries = [r for r in rows if r[1] == b"Main"]
    d.need(stream.i == len(raw) and len(entries) == 1, "unexpected installed Main archive")
    entry = entries[0]
    source = zlib.decompress(entry[2]).decode("utf-8")
    anchor = "    Game.set_up_system"
    d.need(source.count(anchor) == 1 and "BlueMapIDJohtoPhysicalQA" not in source, "invalid native bootstrap")
    hook = '''
    begin
      load "Data/johto_physical_start_native.rb"
      BlueMapIDJohtoPhysicalQA.install
    rescue StandardError => error
      File.binwrite(File.join(ENV.fetch("BLUE_MAPID_JOHTO_PHYSICAL_PROOF"),"error.txt"),error.full_message)
      exit! 1
    end
'''
    entry[2] = RubyString(zlib.compress(source.replace(anchor, anchor + hook).encode("utf-8")))
    return b"\x04\x08" + dump(rows)


def wait(job, pid, game, slot, proof, nonce, key, *, expected=None, timeout=45, advance_title=False):
    next_press = time.monotonic() + 3
    deadline = time.monotonic() + timeout
    target = proof / (key + ".txt")
    while time.monotonic() < deadline:
        error = proof / "error.txt"
        if error.is_file():
            raise RuntimeError(error.read_text(encoding="utf-8", errors="replace"))
        if target.is_file():
            line = target.read_text(encoding="utf-8").strip()
            d.need(line.startswith(nonce + ","), "unrelated native proof: " + key)
            value = line.split(",", 1)[1]
            d.need(expected is None or value == expected, f"{key} differs: {value!r} != {expected!r}")
            return value
        if job.poll(0) is not None:
            break
        windows = windows_for({pid})
        d.need(not any(w["type"] == "dialog" for w in windows), "native title or field error dialog")
        if advance_title and time.monotonic() >= next_press and any(w["type"] == "SDL game window" for w in windows):
            physical_space(job, pid, game, slot)
            next_press = time.monotonic() + 1.25
        time.sleep(.10)
    cues = sorted(f.name for f in proof.glob("*.txt"))
    log = proof / "native.log"
    raise RuntimeError(f"native checkpoint absent: {key}; observed {cues}\n" +
                       (log.read_text(encoding="utf-8", errors="replace")[-5000:] if log.is_file() else ""))


def one_region(game, proof_root, saves):
    """Caller stages one Marshaled Main hook + Mesa; this owns a brand-new hosted profile."""
    d.need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
           os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("GITHUB_REPOSITORY") == REPO,
           "only disposable GitHub-hosted Windows is approved")
    d.need(proof_root.resolve(strict=True).is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)) and
           saves == d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR),
           "proof root or disposable save path differs")
    root = proof_root / "johto"
    root.mkdir()
    saves.mkdir(exist_ok=False)
    slot = saves / "File A.rxdata"
    case_env = {k: v for k, v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN", "SECRET", "PASSWORD"))}
    case_env.update(BLUE_MAPID_PHYSICAL_PROLOGUE_QA="1", BLUE_MAPID_JOHTO_PHYSICAL_SAVES=str(saves),
                    GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    pid_new = None
    partner = None
    digest = None

    for mode in ("new", "continue"):
        proof = root / mode
        proof.mkdir()
        nonce = secrets.token_hex(16)
        env = {**case_env, "BLUE_MAPID_JOHTO_PHYSICAL_PROOF": str(proof),
               "BLUE_MAPID_JOHTO_PHYSICAL_NONCE": nonce, "BLUE_MAPID_JOHTO_PHYSICAL_MODE": mode}
        if mode == "continue":
            env["BLUE_MAPID_JOHTO_PHYSICAL_PARTY_ID"] = partner
        with (proof / "native.log").open("xb") as log, OwnedWindowsJob() as owned:
            pid = owned.start(game / "Game.exe", game, env, log, ())

            def observe(key, expected=None, *, timeout=45, advance=False):
                value = wait(owned, pid, game, slot, proof, nonce, key, expected=expected,
                             timeout=timeout, advance_title=advance)
                print(f"MAPID_JOHTO_PHYSICAL_STAGE {mode} {key}={value}", flush=True)
                return value

            opening = Opening(owned, pid, game, saves, proof, nonce)
            try:
                if mode == "new":
                    pid_new = pid
                    observe("title", "New Game", timeout=80, advance=True)
                    time.sleep(.55)
                    opening.press()
                    observe("region_menu", SELECTION_LABELS)
                    time.sleep(.55)
                    for _ in range(2):
                        opening.press(2, duration=.12)
                    opening.press()
                    observe("initial", "1002,13,34,2,party=0", timeout=60)
                    d.need(not slot.exists(), "save appeared before entering the lab")
                    opening.approach(1002, 1, "touch")
                    observe("lab", "1074,10,11")
                    opening.approach(1074, 2, "use")
                    observe("elm_open", "1074,2")
                    opening.checkpoint("elm_done", seconds=35, advance=True)
                    opening.approach(1074, 3, "use")
                    observe("ball_open", "1074,3,CHIKORITA")
                    awarded = opening.checkpoint("ball_done", seconds=35, advance=True).split(",")
                    d.need(len(awarded) == 3 and awarded[:2] == ["CHIKORITA", "5"] and
                           awarded[2].isascii() and awarded[2].isdigit(), "real starter proof differs")
                    partner = awarded[2]
                    opening.approach(1074, "exit", "touch")
                    observe("round_trip_field", "1002,5,22")
                    opening.save("1002,5,22")
                    d.need(d.plain(slot).is_file() and sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
                           "unexpected slot inventory after File A save")
                    digest = sha256(slot.read_bytes()).hexdigest()
                else:
                    d.need(pid != pid_new, "Continue did not start a new process")
                    observe("title", "File A", timeout=80, advance=True)
                    time.sleep(.55)
                    opening.press()
                    observe("continued", "File A,1002,5,22,CHIKORITA,5," + partner, timeout=60)
                    d.need(owned.poll(0) is None, "cold Continue stopped unexpectedly")
                    owned.stop()
                    d.need(not owned.pids() and sha256(slot.read_bytes()).hexdigest() == digest and
                           sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
                           "cold Continue changed saved bytes or created a slot")
            finally:
                if owned.pids():
                    owned.stop()
    print(MARKER, "title_starter_menu=0 start=1002:13:34 party_before=0 elm=1074:2 "
          "ball=1074:3 species=CHIKORITA level=5 return=1002:5:22 continue=File_A same_partner=1 "
          "save_unchanged=1 badges=0", flush=True)
    return {"region": "JOHTO", "start": (1002,13,34), "lab": 1074, "starter": "CHIKORITA",
            "return": (1002,5,22), "cold_continue": True}


def run(root, tmp, mesa, revision):
    d.need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
           os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("GITHUB_REF") == REF and
           tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and revision == os.getenv("GITHUB_SHA") and
           mesa.is_relative_to(tmp), "Johto physical start proof is only for its hosted Windows branch")
    root = d.own(root)
    localhost = Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    d.need(root == localhost / "BlueMapIDLabDeployment", "not the installed isolated Lab root")
    state_path = d.plain(root / "state.json")
    old_pointer = state_path.read_bytes()
    state = d.read_state(root)["current"]
    d.need(state["revision"] == revision, "installed revision does not match this workflow")
    folder = root / "versions" / revision
    game = folder / "runtime"
    d.verify(folder, revision, state["manifest_sha256"])
    proof = tmp / "blue-mapid-johto-physical-native-start"
    proof.mkdir()
    script = d.plain(game / "Data/Scripts.rxdata")
    raw = script.read_bytes()
    hook = d.plain(game / "Data/johto_physical_start_native.rb")
    mutable_log = d.plain(game / "Data/blue-radical-ai.log")
    d.need(not hook.exists() and not mutable_log.exists(), "stale native observer or runtime diagnostic")
    added = []
    try:
        for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
            src, dst = d.plain(mesa / "x64" / name), d.plain(game / name)
            d.need(not dst.exists(), "would overwrite installed renderer")
            if src.is_file():
                with dst.open("xb") as stream:
                    added.append(dst)
                    stream.write(src.read_bytes())
        d.need(any(p.name == "opengl32.dll" for p in added), "verified runner Mesa is missing")
        with hook.open("xb") as stream:
            added.append(hook)
            stream.write(Path(__file__).with_suffix(".rb").read_bytes())
        script.write_bytes(inject(raw))
        # mkxp uses the Windows known folder, not child APPDATA overrides.
        # Preserve the preceding runner-only regression if it used this path.
        saves = d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR)
        held = d.plain(saves.with_name("Windows Isolado - prior Johto physical QA"))
        produced = d.plain(saves.with_name("Windows Isolado - Johto physical QA result"))
        d.need(not os.path.lexists(held) and not os.path.lexists(produced), "stale disposable QA profile")
        old_slot = d.plain(saves / "File A.rxdata")
        before_save = None
        if os.path.lexists(saves):
            d.need(old_slot.is_file() and sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
                   "existing hosted QA profile contains unrelated slots")
            before_save = sha256(old_slot.read_bytes()).hexdigest()
            saves.rename(held)
        try:
            results = one_region(game, proof, saves)
        finally:
            if os.path.lexists(saves):
                d.all_parents(saves).rename(produced)
            if before_save is not None:
                held.rename(saves)
                d.need(sha256(old_slot.read_bytes()).hexdigest() == before_save,
                       "preceding hosted QA slot changed")
    finally:
        script.write_bytes(raw)
        for item in added:
            deadline = time.monotonic() + 5
            while True:
                try:
                    item.unlink()
                    break
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.10)
        if mutable_log.is_file():
            mutable_log.unlink()
        d.need(state_path.read_bytes() == old_pointer, "installed pointer changed")
        d.verify(folder, revision, state["manifest_sha256"])
    print("MAPID_JOHTO_PHYSICAL_RUNTIME_RESTORED", flush=True)
    return results

if __name__ == "__main__":
    run(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:4]), sys.argv[4])
