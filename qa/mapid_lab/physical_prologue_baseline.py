"""Build the real MapID base in a hosted scratch checkout without Game.exe."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "qa/mapid_lab"), str(ROOT)]
from scripts.mapid_windows.acquire_inputs import acquire_inputs
from scripts.mapid_windows.deployment import all_parents, need
from scripts.mapid_windows.stage_checkout import stage_recipe
from integrated_gate_a_native import compose, extend, stage_hoenn, stage_unova_witness, stage_kalos_witness
from scripts.mapid_windows.runtime_kanto import prepare as prepare_kanto
from decades_9000_install import stage_decades
from server.ruby_marshal import loads, text

BRANCH = "refs/heads/qa/mapid-physical-starters"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
OWNED = {1002: "New Bark", 2000: "Littleroot", 2001: "101", 2004: None,
         3000: None, 3001: None, 3002: "Twinleaf", 3003: None, 3004: "201",
         3005: "Verity", 3009: "Verity"}


def preflight(tmp, seven, git):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == BRANCH and
         tmp == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True), "hosted scratch only")
    local = Path(os.environ["LOCALAPPDATA"]) / "BlueMapIDLabDeployment"
    need(not local.exists(), "this source-only workflow refuses an existing install")
    archive = acquire_inputs(tmp, seven, git)
    stage_recipe(tmp, seven, token=os.environ.get("GH_TOKEN"), johto_archive=archive)
    game = all_parents(ROOT / ".blue-work/kanto-mapid-reindexed-182").resolve(strict=True)
    compose(game, tmp)
    initial, mounted = extend(game, tmp)
    need(len(initial) == 990, "baseline index count changed")
    prepare_kanto(game, tmp / "blue-mapid-pilot-former.json")
    stage_hoenn(game, tmp, witness=False, start_metadata=True)
    stage_unova_witness(game, tmp, witness=False)
    stage_kalos_witness(game, tmp, mounted, witness=False)
    stage_decades(ROOT, game, tmp)
    data = game / "Data"
    index_bytes = (data / "MapInfos.rxdata").read_bytes()
    tile_bytes = (data / "Tilesets.rxdata").read_bytes()
    index, palette = loads(index_bytes), loads(tile_bytes)
    need(len(index) == 990 and 1074 not in index and not (data / "Map1074.rxdata").exists(),
         "delivered map ownership or physical Elm slot changed")
    baseline = json.loads((tmp / "blue-mapid-ib02.json").read_text(encoding="utf-8"))
    counts, report = {}, {}
    for mid, label in OWNED.items():
        rel = f"Data/Map{mid:03d}.rxdata"
        raw = (game / rel).read_bytes()
        digest = sha256(raw).hexdigest()
        name = text(index[mid].attrs["@name"])
        need(label is None or label.casefold() in name.casefold(), "wrong region map label")
        # New Bark was composed during Gate A; it is not in all IB02 rows.
        reference = baseline["staged_sha256"].get(rel)
        need((mid == 1002 and reference is None) or digest == reference,
             "candidate base map differs from IB02: " + rel)
        src = loads(raw)
        tid = src.attrs["@tileset_id"]
        need(type(tid) is int and 0 < tid < len(palette) and
             palette[tid].attrs["@id"] == tid, "basemap palette slot is not coherent")
        events = len(src.attrs["@events"])
        report[rel] = {"sha256": digest, "tileset_slot": tid, "existing_events": events}
        counts[mid] = tid
    need([counts[i] for i in (2000,2001,2004)] == [48,48,51] and
         [counts[i] for i in (3000,3001,3003,3002,3004,3005,3009)] == [75,75,75,76,77,78,81],
         "historical palette assumptions differ from the freshly built base")
    need(not local.exists(), "this workflow must neither install nor launch the game")
    spec = {"scope":"source_assembly_only","map_count":990,"active_events_installed":False,"game_exe_started":False,
            "controls":{"MapInfos":sha256(index_bytes).hexdigest(),"Tilesets":sha256(tile_bytes).hexdigest()},
            "maps":report}
    with (tmp / "physical-prologue-baseline-report.json").open("x", encoding="utf-8") as f:
        json.dump(spec,f,indent=2)
    print("MAPID_PHYSICAL_BASELINE_REAL_TABLES_OK maps=990 checked_prologues=3"
          " indexed_elm=0 title_enabled=0 game_exe_started=0")


if __name__ == "__main__":
    preflight(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve(strict=True),
              Path(shutil.which("git")).resolve(strict=True))
