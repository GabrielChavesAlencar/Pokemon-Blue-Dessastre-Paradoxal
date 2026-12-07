"""Build the real MapID base in a hosted scratch checkout without Game.exe."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "qa/mapid_lab"), str(ROOT / "scripts/regions"), str(ROOT)]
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
    game, spec = compose_verified_baseline(tmp)
    need(not local.exists(), "hosted source-only workflow must not install or launch the game")
    return game, archive, spec


def compose_verified_baseline(tmp):
    """Verify the real terrain owned by a previously staged recipe checkout."""
    tmp = all_parents(Path(tmp)).resolve(strict=True)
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
    spec = {"scope":"source_assembly_only","map_count":990,"active_events_installed":False,"game_exe_started":False,
            "controls":{"MapInfos":sha256(index_bytes).hexdigest(),"Tilesets":sha256(tile_bytes).hexdigest()},
            "maps":report}
    with (tmp / "physical-prologue-baseline-report.json").open("x", encoding="utf-8") as f:
        json.dump(spec,f,indent=2)
    print("MAPID_PHYSICAL_BASELINE_REAL_TABLES_OK maps=990 checked_prologues=3"
          " indexed_elm=0 title_enabled=0 game_exe_started=0")
    return game, spec


def join_proposals(game, archive, tmp, seven, spec, *, portable=False):
    if portable:
        area=all_parents(ROOT.parent).resolve(strict=True)
        need(os.name=="nt" and ROOT==area/"project" and area.name.startswith("recipe-") and
             tmp==area/"scratch" and seven==area/"x64/7za.exe",
             "portable join requires the installed recipe staging area")
    result = collect_detached_proposals(game, archive, tmp, seven, spec)
    need(portable or not (Path(os.environ["LOCALAPPDATA"])/"BlueMapIDLabDeployment").exists(),
         "detached preparation changed the composed game")
    return result


def join_android_ci_proposals(game, archive, tmp, seven, spec):
    """Use source-only assembly in its own specifically owned Linux runner."""
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    tmp = all_parents(tmp).resolve(strict=True)
    archive = all_parents(archive).resolve(strict=True)
    need(sys.platform == "linux" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-android-integrated-parity" and
         ROOT == Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True) and
         tmp.parent == runner and tmp.name.startswith("android-kanto-stage-") and
         game.resolve(strict=True) == ROOT/".blue-work/kanto-mapid-reindexed-182" and
         archive.is_relative_to(tmp) and archive.is_file() and seven.is_file() and
         not spec["game_exe_started"] and spec["map_count"] == 990,
         "Android source assembly requires its disposable read-only workflow")
    return collect_detached_proposals(game, archive, tmp, seven, spec)


def collect_detached_proposals(game, archive, tmp, seven, spec):
    """Shared source-only input QA. No player installation or script execution."""
    from scripts.mapid_windows.physical_prologue_package import (
        CONNECTIONS, INDEX, JOHTO_EXTRA, PALETTES, SHAPES, join_detached_recipes
    )
    from johto_elm_mapid_prepare import prepare_elm_payload
    from hoenn_physical_birch_package import build_historical_ib02_opening_candidate
    from hoenn_physical_birch_connections import export_with_verified_seam
    from sinnoh_prepare_payload import prepare_sinnoh_payload
    from sinnoh_physical_prologue_export import add_connections

    def read(rel):
        return all_parents(game / rel).read_bytes()

    j = prepare_elm_payload(game_scratch=game,
                            johto_extracted=tmp/"blue-mapid-inert-johto/Remastered Kanto Johto Map Pack",
                            johto_archive=archive, decades_reference=ROOT/"game", scratch_parent=tmp,
                            sevenzip=seven, expected_count=990, recipe_project=ROOT)
    h = build_historical_ib02_opening_candidate(
        {f"Data/Map{mid}.rxdata":read(f"Data/Map{mid}.rxdata") for mid in SHAPES["HOENN"][0]}
    )
    s, passive = prepare_sinnoh_payload(game, tmp/"mapid-sinnoh-sr02/terrain", tmp, baseline_report=spec)
    need(passive["provider_enabled"] is False and passive["can_install"] is False,
         "unexpected region activation")
    original_connections = read(CONNECTIONS)
    need(s.pop(CONNECTIONS, original_connections) == add_connections(original_connections),
         "Sinnoh export attempted to change existing edges")
    combined = add_connections(export_with_verified_seam(original_connections))
    changed = {f"Data/Map{mid}.rxdata" for mids, _ in SHAPES.values() for mid in mids} - {"Data/Map1074.rxdata"}
    before = {path:read(path) for path in changed | {INDEX, PALETTES, CONNECTIONS}}
    for path in JOHTO_EXTRA | {"Data/Map1074.rxdata"}:
        if os.path.lexists(game / path):
            before[path] = read(path)
    leases = {path: spec["maps"][path]["sha256"] for path in changed}
    leases.update({INDEX:spec["controls"]["MapInfos"], PALETTES:spec["controls"]["Tilesets"],
                   CONNECTIONS:sha256(original_connections).hexdigest()})
    overrides, report = join_detached_recipes(before=before, before_hashes=leases, johto=j, hoenn=h,
                                               sinnoh_graft=s, sinnoh_connections=combined)
    need(all(read(path)==blob for path,blob in before.items()) and
         not (game/"Data/Map1074.rxdata").exists(),
         "detached preparation changed the composed game")
    expected = {1002:1,1074:5,2000:1,2001:5,2004:6}
    event_inventory = {mid:len(loads(overrides[f"Data/Map{mid}.rxdata"]).attrs["@events"])
                       for mids,_ in SHAPES.values() for mid in mids}
    need(all(event_inventory[mid]==n for mid,n in expected.items()) and
         sum(event_inventory[m] for m in SHAPES["SINNOH"][0])==16,
         "joined event inventory is incomplete")
    report.update(event_inventory=event_inventory, game_exe_started=False, installer_created=False)
    with (tmp/"physical-prologue-joined-report.json").open("x",encoding="utf-8") as out:
        json.dump(report,out,indent=2)
    print("MAPID_PHYSICAL_REAL_JOIN_OK baseline=990 proposed=991 maps=11 connections_added=3"
          " title_enabled=0 game_exe_started=0 installed=0")
    return overrides, report, j["proof"], h.manifest(), passive


if __name__ == "__main__":
    tmp, seven = (Path(x).resolve(strict=True) for x in sys.argv[1:3])
    game, archive, spec = preflight(tmp, seven, Path(shutil.which("git")).resolve(strict=True))
    if sys.argv[3:] == ["--join-prologues"]:
        join_proposals(game, archive, tmp, seven, spec)
    elif sys.argv[3:]:
        raise SystemExit("unexpected argument")
