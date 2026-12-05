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
import re

from kanto_reindexed_build import MARKER as KANTO_MARKER, stage_verified
from paldea_cabo_poco import (
    DIR, HERE, ID, ROOT, anchor_pallet, json_read, layout, need, read, serialize, stage_payload,
)
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from server.ruby_marshal import loads

MARKER = "MAPID_PALDEA_CP02_NATIVE_CABO_POCO_TERRACES_AND_COAST_OK"
BRANCH = "refs/heads/qa/mapid-pilot-paldea-cabo-poco"
A04Z_BRANCH = "refs/heads/qa/mapid-paldea-a04z-south-gate-proof"
PILOT_REPOSITORY = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
ACADEMY_BRANCH = "refs/heads/qa/mapid-paldea-a04ab-academy-native"
FIRST_MOM_BRANCH = "refs/heads/qa/mapid-paldea-a03p-first-mom-native-draft"
CLAVELL_BRANCH = "refs/heads/qa/mapid-paldea-a03q-clavell-source"
EQUIPMENT_BRANCH = "refs/heads/qa/mapid-paldea-a03r-equipment-desk-source"
HOME_BRANCH = "refs/heads/qa/mapid-paldea-a03l-player-home-native-draft"
RESPAWN_BRANCH = "refs/heads/qa/mapid-paldea-a04ac-los-platos-stock-respawn"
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
      case ENV.fetch("BLUE_PALDEA_CABO_POCO_MODE")
      when "prepare"
        root = File.realpath(ENV.fetch("BLUE_PALDEA_CABO_POCO_PROFILE"))
        nonce = ENV.fetch("BLUE_PALDEA_CABO_POCO_NONCE")
        raise "invalid Kanto-only compile fixture" unless File.basename(root).casecmp?("blue-paldea-cabo-poco-profile") &&
          nonce.match?(/\\A[0-9a-f]{24}\\z/) && !File.exist?("Data/Map8000.rxdata")
        File.binwrite(File.join(root,"prepare.txt"), [nonce, "KANTO_COMPILED_WITHOUT_8000"].join(","))
      when "walk"
        load "Data/paldea_cabo_poco_native.rb"
        PaldeaCaboPocoNative.run
      else
        raise "unknown Cabo Poco proof mode"
      end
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
    for path in (data / "Map8000.rxdata", data / PROBE, data / ROUTE, proof, error):
        need(not os.path.lexists(path), "overlay or proof output already present")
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

    def execute(mode, witness, expected, attempts):
        for i in range(1, attempts+1):
            logfile = profile / f"process-{mode}-{i}.txt"
            with logfile.open("xb") as log:
                proc = subprocess.Popen([str(game/"Game.exe")], cwd=game, stdin=subprocess.DEVNULL,
                                        stdout=log, stderr=subprocess.STDOUT,
                                        env={**env,"BLUE_PALDEA_CABO_POCO_MODE":mode})
                try:
                    status = proc.wait(timeout=180)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    status = "timeout"
            if error.exists():
                raise RuntimeError(error.read_text(encoding="utf8", errors="replace")[-9000:])
            tail = logfile.read_text(encoding="utf8", errors="replace")[-7000:]
            need(status == 0, f"Game.exe failed ({mode}/{status}):\n{tail}")
            if witness.exists():
                need(witness.read_text(encoding="ascii") == expected, "wrong Game.exe receipt")
                return i
            need(i < attempts, f"missing Game.exe evidence ({mode}):\n{tail}")
        raise AssertionError("unreachable recipe")

    def clean_runtime():
        need((data / "PluginScripts.rxdata").is_file(), "native compiler plugin cache missing")
        need(not (data / "blue-compile-request.txt").exists(), "native compile request not consumed")
        need(not any((profile/"saves").iterdir()), "native terrain proof wrote a save")

    # Establish the exact post-compile Kanto baseline BEFORE mounting the
    # new terrain: the stock compiler can normalize map events on first boot.
    compiled = execute("prepare", profile/"prepare.txt", f"{nonce},KANTO_COMPILED_WITHOUT_8000", 2)
    clean_runtime()
    need(not (data / "Map8000.rxdata").exists(), "Cabo Poco present during Kanto-only compile")
    print("MAPID_PALDEA_KANTO_BASE_PRECOMPILED_BEFORE_OVERLAY", flush=True)

    spec = json_read(HERE / "paldea_cabo_poco_layout.json")
    files, staged = stage_payload(lambda rel:read(game, rel), "installed", spec,
                                  json_read(HERE / "extended_registry.json"),
                                  json_read(HERE / "paldea_lab_candidate.json"))
    _, _, passage, art = anchor_pallet(lambda rel:read(game, rel), "installed")
    steps = plan_route(spec, layout(spec), passage)
    walks = sum(row[3] for row in steps)
    denials = len(steps) - walks
    need(walks == 132 and denials == 6, "fixed itinerary changed; review all native coordinates")

    def map_names():
        return {f"Data/{p.name}" for p in data.iterdir()
                if re.fullmatch(r"Map[0-9]+\.rxdata",p.name,re.IGNORECASE)}

    baseline_maps = map_names()
    need(len(baseline_maps) == 385 and "Data/Map8000.rxdata" not in baseline_maps,
         "expected exactly 207 Decades and 178 audited Kanto maps")
    protected = sorted(baseline_maps | {"Data/Tilesets.rxdata", "Data/map_connections.dat",
                                        f"Graphics/Tilesets/{art}.png"})
    fingerprints = lambda: {
        name:hashlib.sha256(read(game,name)).hexdigest() for name in protected
    }
    previous = fingerprints()
    connections = loads(read(game,"Data/map_connections.dat"))
    need(isinstance(connections,list) and
         all(isinstance(row,list) and len(row) >= 4 and ID not in (row[0],row[3]) for row in connections),
         "compiled predecessor already links Cabo Poco")
    for name, payload in files.items():
        (game/name).write_bytes(payload)
    need(fingerprints() == previous, "pilot overlay wrote protected compiled files")
    shutil.copy2(Path(__file__).with_suffix(".rb"), data / PROBE)
    (data / ROUTE).write_bytes(serialize([staged["palette_id"], spec["landmarks"]["spawn"], steps]))
    print("MAPID_PALDEA_CP02_OVERLAY_STAGED", flush=True)
    executed = execute("walk", proof, f"{nonce},{MARKER},{ID},{walks},{denials}", 1)
    print(f"MAPID_PALDEA_CP02_ENGINE_WALK_RECEIPT_OK moves={walks} denied={denials}", flush=True)

    clean_runtime()
    need(map_names() == baseline_maps | {"Data/Map8000.rxdata"}, "native walk changed map inventory")
    later = fingerprints()
    differences = [name for name in protected if previous[name] != later[name]]
    need(not differences, f"native proof modified compiled maps or shared assets: {differences[:12]}")
    for name, payload in files.items():
        need(read(game,name) == payload, f"native proof rewrote staged map or index: {name}")
    staged.update(marker=MARKER, native_gameplay_tested=True, native_test_scope="C01 terrain only",
                  verified_move_count=walks, blocked_attempt_count=denials,
                  kanto_compile_attempts=compiled, walk_process_attempts=executed,
                  previous_maps_preserved=len(baseline_maps), protected_asset_count=len(protected),
                  save_files_written=0)
    with receipt.open("x", encoding="utf8") as out:
        json.dump(staged, out, indent=2)
        out.write("\n")
    print(MARKER)


def kanto_prepare_runner(*, allow_a04z=False, allow_academy=False, allow_respawn=False, allow_home=False, allow_first_mom=False, allow_clavell=False, allow_equipment=False):
    if os.name != "nt" or os.getenv("GITHUB_ACTIONS") != "true":
        return False
    ref = os.getenv("GITHUB_REF")
    if ref == BRANCH:
        return True
    return (((allow_a04z and ref == A04Z_BRANCH) or (allow_academy and ref == ACADEMY_BRANCH)
             or (allow_respawn and ref == RESPAWN_BRANCH) or (allow_home and ref == HOME_BRANCH)
             or (allow_first_mom and ref == FIRST_MOM_BRANCH) or (allow_clavell and ref == CLAVELL_BRANCH)
             or (allow_equipment and ref == EQUIPMENT_BRANCH))
            and os.getenv("GITHUB_REPOSITORY") == PILOT_REPOSITORY
            and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted")


def prepare_kanto(receipt, *, allow_a04z=False, allow_academy=False, allow_respawn=False, allow_home=False, allow_first_mom=False, allow_clavell=False, allow_equipment=False):
    work = (ROOT/".blue-work").resolve(strict=True)
    source = (work/"frlg-source/Essentials FRLG").resolve(strict=True)
    out = work/"kanto-mapid-reindexed-178"
    base = (ROOT/"game").resolve(strict=True)
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(kanto_prepare_runner(allow_a04z=allow_a04z, allow_academy=allow_academy,
                              allow_respawn=allow_respawn, allow_home=allow_home, allow_first_mom=allow_first_mom,
                              allow_clavell=allow_clavell, allow_equipment=allow_equipment)
         and work.parent == ROOT and base.parent == ROOT and source.is_relative_to(work)
         and not os.path.lexists(out) and receipt.resolve().parent == runner and not os.path.lexists(receipt),
         "Kanto build requires a clean pilot runner")
    stage_verified(base, source, out, receipt)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
