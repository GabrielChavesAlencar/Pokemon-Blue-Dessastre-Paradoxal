"""Disjoint Windows runner harness for the Cabo Poco terrain; not an installer."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import zlib
from collections import deque

from kanto_reindexed_build import MARKER as KANTO_MARKER, stage_verified
from paldea_cabo_poco import (
    DIR, HERE, ID, ROOT, anchor_pallet, json_read, layout, need, read, serialize, stage_payload,
)
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from server.ruby_marshal import loads

MARKER = "MAPID_PALDEA_CP02_NATIVE_CABO_POCO_TERRACES_AND_COAST_OK"
BRANCH = "refs/heads/qa/mapid-pilot-paldea-cabo-poco"
PROBE = "paldea_cabo_poco_native.rb"
ROUTE = "blue-paldea-cabo-poco-native-route.dat"
# Waypoints force each staircase tile to be walked in each direction. Direction
# after a checkpoint means a failed physical movement attempt, not just an oracle.
SCHEDULE = (
    ("player_home_front", 8), ("yard", None), ("poco_path_approach", 8),
    ((18, 13), None), ((15, 14), 2), ((18, 14), None), ("upper_steps", None),
    ((18, 16), None), ("nemona_home_front", 8), ("nemona_courtyard", None),
    ((33, 21), 2), ((30, 20), None), ((30, 21), None), ("beach_steps", None),
    ((30, 23), None), ("beach_court", None), ("beach", None), ((40, 28), 6),
    ((30, 23), None), ("beach_steps", None), ((30, 21), None), ((30, 20), None),
    ((18, 16), None), ("upper_steps", None), ((18, 14), None), ((18, 13), None),
    ("spawn", None),
)
KEY = {(0, 1): 2, (-1, 0): 4, (1, 0): 6, (0, -1): 8}


def plan_route(spec, planes, passage):
    w, h = spec["width"], spec["height"]

    def walkable(a, delta):
        dx, dy, out, into = delta
        b = (a[0] + dx, a[1] + dy)
        return (0 <= b[0] < w and 0 <= b[1] < h and
                all(not (tiles[a[0] + a[1] * w] and passage[tiles[a[0] + a[1] * w]] & out)
                    and not (tiles[b[0] + b[1] * w] and passage[tiles[b[0] + b[1] * w]] & into)
                    for tiles in planes))

    def find(a, b):
        todo = deque([a])
        routes = {a: []}
        while todo:
            c = todo.popleft()
            if c == b:
                return routes[c]
            for delta in DIR:
                dx, dy, _, _ = delta
                dest = (c[0] + dx, c[1] + dy)
                if dest not in routes and walkable(c, delta):
                    routes[dest] = routes[c] + [[KEY[dx, dy], *dest, True]]
                    todo.append(dest)
        raise ValueError(f"static route missing: {a} to {b}")

    start = at = tuple(spec["landmarks"]["spawn"])
    witness = []
    for target, deny in SCHEDULE:
        point = tuple(spec["landmarks"][target]) if isinstance(target, str) else target
        steps = find(at, point)
        need(steps, f"non-moving checkpoint: {target!r}")
        witness.extend(steps)
        if deny:
            delta = next(d for d in DIR if KEY[d[0], d[1]] == deny)
            need(not walkable(point, delta), f"missing sealed transition: {target!r}")
            witness.append([deny, *point, False])
        at = point
    need(at == start and sum(not row[3] for row in witness) == 6, "native itinerary scope changed")
    return witness


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    need(len(mains) == 1 and stream.i == len(raw), "unexpected Game.exe Main archive")
    script = zlib.decompress(mains[0][2]).decode("utf8")
    hook = "    Game.set_up_system"
    need(script.count(hook) == 1 and "PaldeaCaboPocoNative" not in script, "unexpected proof hook")
    test = '''    begin
      load "Data/paldea_cabo_poco_native.rb"
      PaldeaCaboPocoNative.run
    rescue Exception => error
      File.binwrite("Data/blue-paldea-cabo-poco-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    mains[0][2] = RubyString(zlib.compress(script.replace(hook, test+hook).encode("utf8")))
    return b"\x04\x08" + dump(rows)


def run(game, kanto_receipt, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game = game.resolve(strict=True)
    receipt = receipt.resolve()
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_REF") == BRANCH
         and game == (ROOT / ".blue-work/kanto-mapid-reindexed-178").resolve() and
         receipt.parent == runner and not os.path.lexists(receipt), "native pilot is runner/branch-only")
    proven = json_read(kanto_receipt)
    need(proven["marker"] == KANTO_MARKER and proven["installed_in_sandbox"] == 178,
         "missing verified Kanto predecessor")
    data = game / "Data"
    proof, error = data / "blue-paldea-cabo-poco-pass.txt", data / "blue-paldea-cabo-poco-error.txt"
    protected = ("Data/Map276.rxdata", "Data/Map278.rxdata", "Data/Tilesets.rxdata")
    baseline = {name:read(game, name) for name in protected}
    hashes = lambda items: {name:hashlib.sha256(raw).hexdigest() for name,raw in items.items()}
    previous = hashes(baseline)
    for path in (data / "Map8000.rxdata", data / PROBE, data / ROUTE, proof, error):
        need(not os.path.lexists(path), "overlay or proof output already present")
    spec = json_read(HERE / "paldea_cabo_poco_layout.json")
    files, staged = stage_payload(lambda rel:read(game, rel), "installed", spec,
                                  json_read(HERE / "extended_registry.json"),
                                  json_read(HERE / "paldea_lab_candidate.json"))
    _, _, passage, _ = anchor_pallet(lambda rel:read(game, rel), "installed")
    steps = plan_route(spec, layout(spec), passage)
    walks = sum(row[3] for row in steps)
    denials = len(steps) - walks
    need(walks == 132 and denials == 6, "fixed itinerary changed; review all native coordinates")
    for name, payload in files.items():
        (game/name).write_bytes(payload)
    need(all(read(game, name) == raw for name,raw in baseline.items()), "pilot overlay wrote protected Kanto files")
    shutil.copy2(Path(__file__).with_suffix(".rb"), data / PROBE)
    (data / ROUTE).write_bytes(serialize([staged["palette_id"], spec["landmarks"]["spawn"], steps]))
    scripts = data / "Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll", "libglapi.dll", "libgallium_wgl.dll"):
        renderer = mesa / "x64" / f
        if renderer.is_file():
            shutil.copy2(renderer, game / f)
    need((game / "opengl32.dll").is_file(), "missing software renderer")
    profile = runner / "blue-paldea-cabo-poco-profile"
    profile.mkdir()
    for folder in ("appdata", "local", "home", "saves"):
        (profile / folder).mkdir()
    nonce = secrets.token_hex(12)
    env = {k: v for k, v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN", "SECRET"))}
    env.update(APPDATA=str(profile/"appdata"), LOCALAPPDATA=str(profile/"local"),
               USERPROFILE=str(profile/"home"), BLUE_PALDEA_CABO_POCO_PROFILE=str(profile),
               BLUE_PALDEA_CABO_POCO_NONCE=nonce, GALLIUM_DRIVER="llvmpipe", ALSOFT_DRIVERS="null")
    print("MAPID_PALDEA_CP02_OVERLAY_STAGED", flush=True)
    for i in (1, 2):
        logfile = profile / f"process-{i}.txt"
        with logfile.open("xb") as log:
            proc = subprocess.Popen([str(game/"Game.exe")], cwd=game, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT, env=env)
            try:
                status = proc.wait(timeout=180)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                status = "timeout"
        if error.exists():
            raise RuntimeError(error.read_text(encoding="utf8", errors="replace")[-9000:])
        tail = logfile.read_text(encoding="utf8", errors="replace")[-7000:]
        need(status == 0, f"Game.exe failed ({status}):\n{tail}")
        if proof.exists():
            need(proof.read_text(encoding="ascii") == f"{nonce},{MARKER},{ID},{walks},{denials}",
                 "wrong Game.exe receipt")
            print(f"MAPID_PALDEA_CP02_ENGINE_WALK_RECEIPT_OK moves={walks} denied={denials}", flush=True)
            break
        if i == 2:
            raise RuntimeError("missing native proof after compile:\n"+tail)
    need((data / "PluginScripts.rxdata").is_file(), "native compiler plugin cache missing")
    need(not (data / "blue-compile-request.txt").exists(), "native compile request not consumed")
    need(not any((profile/"saves").iterdir()), "native terrain proof wrote a save")
    after = {name:read(game,name) for name in protected}
    later = hashes(after)
    reserialized = []
    for name, raw in baseline.items():
        changed = raw != after[name]
        if not changed:
            continue
        before_object, after_object = loads(raw), loads(after[name])
        fields = ([k for k,v in before_object.attrs.items() if after_object.attrs.get(k) != v]
                  if hasattr(before_object,"attrs") and hasattr(after_object,"attrs") else [])
        print(f"Compiler byte drift {name}: {previous[name]} -> {later[name]}; differing fields {fields}", flush=True)
        need(before_object == after_object, f"native compiler changed protected RPG objects: {name} {fields}")
        reserialized.append(name)
    staged.update(marker=MARKER, native_gameplay_tested=True, native_test_scope="C01 terrain only",
                  verified_move_count=walks, blocked_attempt_count=denials,
                  launched_game_processes=i, protected_stage_sha256=previous, protected_runtime_sha256=later,
                  protected_compiler_reserialized=reserialized, save_files_written=0)
    with receipt.open("x", encoding="utf8") as out:
        json.dump(staged, out, indent=2)
        out.write("\n")
    print(MARKER)


def prepare_kanto(receipt):
    work = (ROOT/".blue-work").resolve(strict=True)
    source = (work/"frlg-source/Essentials FRLG").resolve(strict=True)
    out = work/"kanto-mapid-reindexed-178"
    base = (ROOT/"game").resolve(strict=True)
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_REF") == BRANCH
         and work.parent == ROOT and base.parent == ROOT and source.is_relative_to(work)
         and not os.path.lexists(out) and receipt.resolve().parent == runner and not os.path.lexists(receipt),
         "Kanto build requires a clean pilot runner")
    stage_verified(base, source, out, receipt)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
