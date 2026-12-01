"""W07a diagnostic Windows matrix; this is not a production startup test."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import shutil
import statistics
import subprocess
import time

from crash_recovery import file_bytes, is_dir, no_link
from migration import atomic, digest
from windows_boot import DONOR, IDS, need, patch


PLANS = {"baseline": [997, 998, 999], "extended": [999, 1000, 10000]}
ORDER = (("baseline", "extended"), ("extended", "baseline"), ("baseline", "extended"))
MARKER = "MAPID_W07A_WINDOWS_NATIVE_DIAGNOSTIC_MATRIX_OK"
RENDERER_ARCHIVE_SHA256 = "da0f71d9181b672c1918f3c342f11118c687f6059a46b16502845160733cc388"
PHASES = ("boot", "route")
MAX_WITNESS_BYTES = 32_000
SLOT = "Blue MapID Lab Synthetic.rxdata"


def map_filename(id_):
    return f"Map{id_:03d}.rxdata"


def verify_input(runner, donor, fixture, mesa, receipt):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true", "isolated hosted Windows only")
    expected = {"blue-mapid-w07a-donor": donor, "lab-fixture": fixture, "blue-mapid-mesa": mesa}
    for name, path in expected.items():
        need(path == runner/name and is_dir(path) and path == path.resolve(strict=True), f"unexpected {name} path")
    need(receipt == runner/"mapid-w07a.json" and not os.path.lexists(receipt), "unexpected receipt path")
    need(subprocess.check_output(["git", "-C", str(donor), "rev-parse", "HEAD"], text=True).strip() == DONOR,
         "donor commit mismatch")
    need((donor/"Game.exe").is_file() and no_link(donor/"Game.exe"), "native executable missing")
    files = list(fixture.iterdir())
    need({p.name for p in files} == {"MapInfos.rxdata", *(map_filename(i) for i in IDS)} and
         all(p.is_file() and no_link(p) and 0 < p.stat().st_size < 100_000 for p in files),
         "not the verified W01 fixture")


def read_json(path):
    need(path.is_file() and no_link(path) and 0 < path.stat().st_size <= MAX_WITNESS_BYTES, "invalid native witness")
    return json.loads(file_bytes(path))


def actual_memory(proc):
    """Read kernel counters through the original Windows Popen handle."""
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (k, ctypes.c_size_t) for k in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage",
                "PeakPagefileUsage", "PrivateUsage"
            )
        ]

    stats = Counters()
    stats.cb = ctypes.sizeof(stats)
    psapi = ctypes.WinDLL("Psapi.dll", use_last_error=True)
    read = psapi.GetProcessMemoryInfo
    read.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    read.restype = wintypes.BOOL
    if not read(wintypes.HANDLE(int(proc._handle)), ctypes.byref(stats), stats.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    values = {"working_set_bytes": stats.WorkingSetSize, "peak_working_set_bytes": stats.PeakWorkingSetSize,
              "private_bytes": stats.PrivateUsage}
    need(values["peak_working_set_bytes"] >= values["working_set_bytes"] > 0 and values["private_bytes"] > 0,
         "OS memory counters are unusable")
    return values


def validate_native(mode, boot, route):
    a, b, c = PLANS[mode]
    home = [a, 11, 6]

    def check(id_, x, flag):
        return {"position": [id_, x, 6], "healing": home, "last_switch": flag}

    expected = [
        check(a, 11, False), check(b, 3, False), check(c, 3, False), check(c, 5, True),
        check(b, 11, True), check(a, 11, True), check(c, 5, True)
    ]
    need(boot["checkpoint"] == expected[0] and route["trace"] == expected, "wrong native checkpoints")
    values = [boot["setup_ns"], boot["ruby_main_to_render_ns"]]
    need(all(type(x) is int and x > 0 for x in values) and boot["ruby_main_to_render_ns"] >= boot["setup_ns"],
         "boot timing missing or invalid")
    for name, count in (("transfers_ns", 4), ("warm_map_load_ns", 9)):
        durations = route[name]
        need(isinstance(durations, list) and len(durations) == count and
             all(type(x) is int and x > 0 for x in durations), f"unmeasured {name}")
    need(type(route["checkpoint_reload_ns"]) is int and route["checkpoint_reload_ns"] > 0 and
         type(route["synthetic_save_bytes"]) is int and route["synthetic_save_bytes"] > 100, "checkpoint timing missing")


def environment(profile, token, mode):
    env = {k: v for k, v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN", "SECRET", "PASSWORD"))}
    env.update(BLUE_MAPID_PROFILE=str(profile), BLUE_MAPID_NONCE=token, BLUE_MAPID_MODE=mode,
               APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"localappdata"), USERPROFILE=str(profile),
               HOME=str(profile), GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    return env


def make_profile(profile):
    profile.mkdir()
    for p in ("appdata", "localappdata", "saves"):
        (profile/p).mkdir()


def run_game(donor, profile, mode):
    token = secrets.token_hex(16)
    log = profile/"native.log"
    out = {}
    memory = {}
    expected = ("prepared",) if mode == "prepare" else PHASES
    try:
        with log.open("xb") as f:
            env = environment(profile, token, mode)
            started = time.perf_counter_ns()
            proc = subprocess.Popen([str(donor/"Game.exe")], cwd=donor, stdin=subprocess.DEVNULL,
                                    stdout=f, stderr=subprocess.STDOUT, env=env)
            try:
                for stage in expected:
                    path = profile/(stage+".json")
                    deadline = time.monotonic() + 100
                    while not path.is_file():
                        need(proc.poll() is None and time.monotonic() < deadline, f"{mode}/{stage} did not arrive")
                        time.sleep(.005)
                    seen = time.perf_counter_ns()
                    witness = read_json(path)
                    need(witness["pid"] == proc.pid and witness["token"] == token and
                         witness["stage"] == stage and witness["mode"] == mode, "native witness identity mismatch")
                    out[stage] = {k: v for k, v in witness.items() if k not in ("pid", "token", "stage", "mode")}
                    if mode != "prepare":
                        need(proc.poll() is None, "native process is not live at memory checkpoint")
                        memory[stage] = actual_memory(proc)
                        atomic(profile/(stage+".ack"), token.encode("ascii"))
                    if stage == "boot":
                        out["host_spawn_to_render_witness_ns"] = seen-started
                need(proc.wait(timeout=15) == 0, f"{mode} runtime failed after final witness")
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=15)
    except (RuntimeError, ValueError, OSError, KeyError, subprocess.TimeoutExpired) as exc:
        error = profile/"stage-error.txt"
        detail = error.read_text(errors="replace")[-2600:] if error.is_file() else ""
        tail = log.read_text(errors="replace")[-1700:] if log.is_file() else ""
        raise RuntimeError(f"{mode} failed: {exc}\n{detail}\n{tail}") from exc

    if mode == "prepare":
        return out["prepared"]
    validate_native(mode, out["boot"], out["route"])
    need(out["host_spawn_to_render_witness_ns"] > 0, "host boot witness timing invalid")
    slots = list((profile/"saves").iterdir())
    need(len(slots) == 1 and slots[0].name == SLOT and slots[0].is_file() and no_link(slots[0]) and
         slots[0].stat().st_size == out["route"]["synthetic_save_bytes"], "extra or wrong map benchmark slot")
    return {"mode": mode, "pid": proc.pid, "measurements": out, "memory": memory}


class ScopedOverlay:
    def __init__(self, data):
        need(is_dir(data) and data == data.resolve(strict=True), "unexpected native Data directory")
        self.data = data
        self.index = data/"MapInfos.rxdata"
        self.stock = file_bytes(self.index)
        self.expected_index = digest(self.stock)
        self.files = {}
        all_ids = {id_ for ids in PLANS.values() for id_ in ids}
        need(not any(os.path.lexists(data/map_filename(i)) for i in all_ids), "stock file overlaps lab plan")

    def restore(self):
        for file, expected in list(self.files.items()):
            need(digest(file_bytes(file)) == expected, f"unrecognized changes in {file.name}; not deleting")
            file.unlink()
            del self.files[file]
        need(digest(file_bytes(self.index)) == self.expected_index, "unrecognized stock index change; not overwriting")
        if self.expected_index != digest(self.stock):
            atomic(self.index, self.stock)
            self.expected_index = digest(self.stock)

    def mount(self, overlay, ids):
        self.restore()
        expected = {map_filename(i) for i in ids}
        need(is_dir(overlay) and {p.name for p in overlay.iterdir()} == expected|{"MapInfos.rxdata"}, "unexpected native overlay output")
        report = {}
        for name in sorted(expected):
            buf = file_bytes(overlay/name)
            need(0 < len(buf) < 100_000, "unexpected native map size")
            dest = self.data/name
            need(not os.path.lexists(dest), "native overlay would overwrite a map")
            atomic(dest, buf)
            self.files[dest] = digest(buf)
            report[name] = {"size_bytes": len(buf), "sha256": self.files[dest]}
        index_bytes = file_bytes(overlay/"MapInfos.rxdata")
        need(len(index_bytes) > len(self.stock), "expected new entries in native index")
        atomic(self.index, index_bytes)
        self.expected_index = digest(index_bytes)
        return {"native_map_index_sha256": self.expected_index, "native_maps": report}


def summarize(samples):
    metrics, pair_rows = {}, {}
    for mode in PLANS:
        group = [r for r in samples if r["mode"] == mode]
        need(len(group) == 3, "expected three native processes per lane")
        per_run = []
        for row in group:
            m = row["measurements"]
            current = {
                "host_spawn_to_render_witness_ns": m["host_spawn_to_render_witness_ns"],
                "ruby_main_to_render_ns": m["boot"]["ruby_main_to_render_ns"],
                "native_start_and_render_ns": m["boot"]["setup_ns"],
                "native_transfer_median_ns": statistics.median(m["route"]["transfers_ns"]),
                "warm_map_load_median_ns": statistics.median(m["route"]["warm_map_load_ns"]),
                "native_checkpoint_reload_ns": m["route"]["checkpoint_reload_ns"],
                **{f"{stage}_{k}": x for stage, memory in row["memory"].items() for k, x in memory.items()}
            }
            per_run.append(current)
            pair_rows.setdefault(row["pair"], {})[mode] = current
        metrics[mode] = {name: statistics.median(d[name] for d in per_run) for name in per_run[0]}
    delta = {k: round(100*(metrics["extended"][k]-baseline)/baseline, 3)
             for k, baseline in metrics["baseline"].items()}
    need(set(pair_rows) == {1, 2, 3} and all(set(p) == set(PLANS) for p in pair_rows.values()),
         "missing baseline or extended comparison pair")
    pairs = {str(i): {k: round(100*(p["extended"][k]-v)/v, 3) for k,v in p["baseline"].items()}
             for i,p in pair_rows.items()}
    return {"median_of_three": metrics, "extended_vs_baseline_pct": delta, "paired_extended_vs_baseline_pct": pairs,
            "performance_acceptance": "not assessed; report diagnostic direction only; no historical variance or approved threshold"}


def run(donor, fixture, mesa, receipt):
    need(os.getenv("RUNNER_TEMP"), "hosted runner temp missing")
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    verify_input(runner, donor, fixture, mesa, receipt)
    root = runner/"blue-mapid-w07a-profile"
    root.mkdir()
    shutil.copytree(fixture, donor/"BlueMapIDFixture")
    for name in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        d = mesa/"x64"/name
        if d.is_file() and no_link(d):
            shutil.copy2(d, donor/name)
    need((donor/"opengl32.dll").is_file(), "headless renderer missing")
    game_hash = hashlib.sha256(file_bytes(donor/"Game.exe")).hexdigest()
    code = Path(__file__).with_name("windows_matrix.rb").read_bytes()
    scripts = donor/"Data"/"Scripts.rxdata"
    atomic(scripts, patch(file_bytes(scripts), code))
    prep = root/"prepare"
    make_profile(prep)
    for mode in PLANS:
        (prep/mode).mkdir()
    plan_proof = run_game(donor, prep, "prepare")
    need(plan_proof["plans"] == PLANS and type(plan_proof["stock_maps"]) is int and plan_proof["stock_maps"] > 0,
         "native plan failed to mount comparable lanes")
    matrix = ScopedOverlay(donor/"Data")
    samples, overlays = [], {}
    try:
        for index, pair in enumerate(ORDER, 1):
            for mode in pair:
                overlay = matrix.mount(prep/mode, PLANS[mode])
                need(mode not in overlays or overlays[mode] == overlay, "native overlay differs between repetitions")
                overlays[mode] = overlay
                profile = root/f"{index}-{mode}"
                make_profile(profile)
                samples.append(dict(pair=index, **run_game(donor, profile, mode)))
    finally:
        matrix.restore()
    need(len({r["pid"] for r in samples}) == 6 and digest(file_bytes(donor/"Game.exe")) == game_hash,
         "expected six separate invocations of the same engine")
    report = {
        "marker": MARKER, "git_revision": os.environ["GITHUB_SHA"], "donor": DONOR,
        "same_executable_sha256": game_hash, "renderer_archive_sha256": RENDERER_ARCHIVE_SHA256,
        "runner": {"os": platform.version(), "arch": os.getenv("RUNNER_ARCH"), "image_os": os.getenv("ImageOS"),
                   "image_version": os.getenv("ImageVersion"), "cpu_count": os.cpu_count()},
        "geometry": "same three 16x12 authored Lab map shapes, event counts, terrain, and checkpoint state; IDs remapped",
        "scope": "Windows hosted synthetic donor Game.exe with patched QA Main; not normal app startup",
        "excluded": "no production or installer assertion; no cache flush, other regions, personal saves, or Android",
        "clock_notes": {"host_boot": "monotonic Python process spawn through first rendered witness observed by 5 ms polling",
                        "ruby_metrics": "native Ruby monotonic clock; load_data reads after route, warm",
                        "memory": "Windows GetProcessMemoryInfo snapshots at rendered boot and after route with checkpoint reload"},
        "preparation": plan_proof, "overlays": overlays, "order": ORDER, "runs": samples, "summary": summarize(samples)
    }
    with receipt.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(MARKER)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for p in ("donor", "fixture", "mesa", "receipt"):
        parser.add_argument(p, type=lambda x: Path(x).absolute())
    run(**vars(parser.parse_args()))
