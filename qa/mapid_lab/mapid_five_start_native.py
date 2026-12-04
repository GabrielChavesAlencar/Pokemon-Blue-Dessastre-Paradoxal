"""Verify three new native New Game paths on the installed five-region Windows title."""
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
from kanto_reindexed_continue import physical_key, physical_space
from windows_owned_job import OwnedWindowsJob, windows_for

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REF = "refs/heads/qa/mapid-five-starts-install"
MARKER = "MAPID_FIVE_STARTS_NATIVE_OK"
CASES = {
    "JOHTO": (2, (1002, 13, 35), ("CHIKORITA", "CYNDAQUIL", "TOTODILE")),
    "HOENN": (3, (2000, 10, 10), ("TREECKO", "TORCHIC", "MUDKIP")),
    "SINNOH": (4, (3002, 18, 18), ("TURTWIG", "CHIMCHAR", "PIPLUP")),
}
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
    d.need(source.count(anchor) == 1 and "BlueMapIDFiveStartQA" not in source, "invalid native bootstrap")
    hook = '''
    begin
      load "Data/mapid_five_start_native.rb"
      BlueMapIDFiveStartQA.install
    rescue StandardError => error
      File.binwrite(File.join(ENV.fetch("BLUE_MAPID_FIVE_PROOF"),"error.txt"),error.full_message)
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


def one_region(game, proof_root, region, saves):
    idx, pos, starters = CASES[region]
    root = proof_root / region.lower()
    root.mkdir()
    saves.mkdir(exist_ok=False)
    slot = saves / "File A.rxdata"
    case_env = {k: v for k, v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN", "SECRET", "PASSWORD"))}
    case_env.update(BLUE_MAPID_FIVE_SAVES=str(saves), BLUE_MAPID_FIVE_REGION=region,
                    GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    prefix = ",".join(map(str, (region, *pos, starters[0], 5))) + ","
    pid_new = None

    for mode in ("new", "continue"):
        proof = root / mode
        proof.mkdir()
        nonce = secrets.token_hex(16)
        env = {**case_env, "BLUE_MAPID_FIVE_PROOF": str(proof), "BLUE_MAPID_FIVE_NONCE": nonce,
               "BLUE_MAPID_FIVE_MODE": mode}
        if mode == "continue":
            env["BLUE_MAPID_FIVE_PARTY_ID"] = partner
        with (proof / "native.log").open("xb") as log, OwnedWindowsJob() as owned:
            pid = owned.start(game / "Game.exe", game, env, log, ())
            def observe(key, expected=None, *, timeout=45, advance=False):
                return wait(owned, pid, game, slot, proof, nonce, key, expected=expected,
                            timeout=timeout, advance_title=advance)
            try:
                if mode == "new":
                    pid_new = pid
                    observe("title", "New Game", timeout=80, advance=True)
                    time.sleep(.55)
                    physical_space(owned, pid, game, slot)
                    observe("region_menu", SELECTION_LABELS)
                    time.sleep(.55)
                    for _ in range(idx):
                        physical_key(owned, pid, game, slot, vk=0x28, scancode=0x50, extended=True, duration=.12)
                        time.sleep(.22)
                    physical_space(owned, pid, game, slot)
                    observe("starter_menu", ",".join(starters) + ",default=0")
                    time.sleep(.55)
                    physical_space(owned, pid, game, slot)
                    field = observe("initial", timeout=60)
                    d.need(field.startswith(prefix), "wrong native initial field or partner")
                    partner = field.removeprefix(prefix)
                    d.need(partner.isascii() and partner.isdigit() and not slot.exists(), "unexpected early save or party identity")
                    coord = ",".join(map(str, pos))
                    observe("field_ready", coord, timeout=15)
                    opening = Opening(owned, pid, game, saves, proof, nonce)
                    time.sleep(.55)
                    opening.press()
                    marker = observe("agent_menu", timeout=15).split(",")
                    d.need(marker[:2] == ["DECADES","KANTO"] and marker[-1].isdigit(),
                           "native regional departure menu was not verified")
                    last = int(marker[-1])
                    observe("agent_cursor_0", "visible", timeout=10)
                    time.sleep(.55)
                    for idx_stay in range(1,last+1):
                        opening.press(2, duration=.12)
                        observe(f"agent_cursor_{idx_stay}", "visible", timeout=10)
                    time.sleep(.35)
                    opening.press()
                    observe("round_trip_field", coord, timeout=15)
                    opening.save(coord)
                    d.need(d.plain(slot).is_file() and sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
                           "native save produced a non-disposable slot inventory")
                    digest = sha256(slot.read_bytes()).hexdigest()
                else:
                    d.need(pid != pid_new, "Continue did not cold-start a new process")
                    observe("title", "File A", timeout=80, advance=True)
                    time.sleep(.55)
                    physical_space(owned, pid, game, slot)
                    observe("continued", "File A," + prefix + partner, timeout=60)
                    ack = proof / "continue-release.txt"
                    with ack.open("xb") as stream:
                        stream.write(f"{nonce},release".encode("ascii"))
                    d.need(owned.poll(10000) == 0 and sha256(slot.read_bytes()).hexdigest() == digest and
                           sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
                           "cold native Continue changed saved bytes or left an extra slot")
            except Exception:
                for p in sorted(proof.glob("*.txt")):
                    line = p.read_text(encoding="utf-8", errors="replace").strip()
                    if line.startswith(nonce + ","):
                        print(region, mode, p.stem, line.split(",", 1)[1], flush=True)
                raise
            finally:
                if owned.pids():
                    owned.stop()
    return pos[0], starters[0]


def run(root, tmp, mesa, revision):
    d.need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
           os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == REF and
           tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) and revision == os.getenv("GITHUB_SHA") and
           mesa.is_relative_to(tmp), "five-region start proof is only for its hosted Windows branch")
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
    proof = tmp / "blue-mapid-five-native-starts"
    proof.mkdir()
    script = d.plain(game / "Data/Scripts.rxdata")
    raw = script.read_bytes()
    hook = d.plain(game / "Data/mapid_five_start_native.rb")
    mutable_log = d.plain(game / "Data/blue-radical-ai.log")
    d.need(not hook.exists() and not mutable_log.exists(), "stale native observer or runtime diagnostic")
    added = []
    results = {}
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
        # The preceding runner-only regression made this disposable Kanto save.
        saves = d.all_parents(Path(os.environ["APPDATA"]) / SAVE_DIR)
        old_slot = d.plain(saves / "File A.rxdata")
        d.need(old_slot.is_file() and sorted(p.name for p in saves.glob("*.rxdata")) == ["File A.rxdata"],
               "expected the preceding disposable Kanto regression slot")
        before_save = sha256(old_slot.read_bytes()).hexdigest()
        held = d.plain(saves.with_name("Windows Isolado - five-start QA prior"))
        d.need(not os.path.lexists(held), "disposable Kanto holding folder already exists")
        saves.rename(held)
        try:
            for region in CASES:
                saved_case = d.plain(saves.with_name("Windows Isolado - five-start QA " + region))
                d.need(not os.path.lexists(saved_case), "disposable regional holding folder already exists")
                try:
                    results[region] = one_region(game, proof, region, saves)
                finally:
                    if os.path.lexists(saves):
                        d.all_parents(saves).rename(saved_case)
        finally:
            d.need(not os.path.lexists(saves), "unexpected active test save directory")
            held.rename(saves)
            d.need(sha256(old_slot.read_bytes()).hexdigest() == before_save,
                   "preceding disposable Kanto save changed")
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
    for region, (mid, species) in results.items():
        print(f"MAPID_FIVE_START_NATIVE_CASE_OK region={region} map={mid} starter={species} level=5 "
              "agent_menu=1 slot=File_A continued=1 slot_bytes_preserved=1 badges=0", flush=True)
    print(MARKER, "menu=Decades,Kanto,Johto,Hoenn,Sinnoh direct=3 continued=3 runtime_restored=1",
          flush=True)


if __name__ == "__main__":
    run(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:4]), sys.argv[4])
