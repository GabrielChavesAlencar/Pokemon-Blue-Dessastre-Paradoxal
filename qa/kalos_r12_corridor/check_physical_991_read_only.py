"""Hosted, read-only Kalos R12 audit of the separately witnessed 991-map parent."""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import re
import subprocess

from server.ruby_marshal import loads, text

REV = "373fccf77f6ee08d6aec00f288531dec65a9e0f5"
PIN = "64580e0677cb6728d72f8b787e7f18d948224ac2c25a3bd5428e4eacdf726ce1"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REF = "refs/heads/qa/mapid-regional-travel-kalos"
MAPS = {5042: ("COUMARINE_MARINA", 31, 21), 5119: ("R12_LESTE", 35, 22),
        5120: ("R12_OESTE", 31, 23), 5140: ("SHALOUR", 37, 25)}
SEAMS = {(2000, "N", 0, 2001, "S", 0), (3002, "N", 2, 3004, "S", 0),
         (3009, "E", 0, 3004, "W", 4)}
MAPFILE = re.compile(r"Map[0-9]+\.rxdata\Z")
PBS = re.compile(r"(?:map_connections|map_metadata|encounters)(?:_[A-Za-z0-9_-]+)?\.txt\Z")
OK = ("KALOS_R12_991_PARENT_READ_ONLY_OK maps=991 graph=110 selected=4 "
      "actors_added=0 delta_exported=0")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(raw):
    return sha256(raw).hexdigest()


def verify_parent(verifier, version, *, rejected_stdout=None):
    verifier.all_parents(version)
    manifest = verifier.plain(version / "manifest.json")
    need(manifest.is_file() and manifest.stat().st_size <= 32*1024*1024,"Unexpected runtime manifest size")
    raw = manifest.read_bytes()
    observed = sha(raw)
    if observed != PIN:
        print(f"KALOS_R12_991_PARENT_PIN_MISMATCH observed={observed} no_export=1", flush=True)
        if rejected_stdout is not None:
            from physical_991_mismatch_diagnostic import emit_untrusted
            emit_untrusted(raw, REV, rejected_stdout)
        raise ValueError("Pinned physical runtime differs; no map inspected")
    verifier.verify(version, REV, PIN)


def audit_index(index, names):
    need(type(index) is dict and len(index) == 991 and
         all(type(mid) is int and 1 <= mid <= 9999 for mid in index) and
         set(range(5000,5165)) <= index.keys() and 1074 in index and
         names == {f"Map{mid:03d}.rxdata" for mid in index}, "Physical map inventory differs")
    for mid, (label, _, _) in MAPS.items():
        row = index[mid]
        need(row.name == "RPG::MapInfo" and text(row.attrs["@name"]) == label and
             row.attrs["@parent_id"] == 0, "Kalos map owner differs")


def audit_graph(graph, index):
    need(type(graph) is list and len(graph) == 110, "Physical graph count differs")
    rows = []
    for r in graph:
        need(type(r) is list and len(r) == 6 and all(type(r[n]) is int for n in (0,2,3,5))
             and r[0] in index and r[3] in index, "Invalid physical graph endpoint")
        need(all(not 5000 <= r[n] <= 5999 for n in (0,3)), "Existing graph touches Kalos")
        rows.append((r[0],text(r[1]),r[2],r[3],text(r[4]),r[5]))
    for edge in SEAMS:
        need(rows.count(edge) + rows.count(edge[3:] + edge[:3]) == 1,
             "Missing/ambiguous official physical seam")


def read_controls(verifier, version):
    runtime = verifier.plain(version / "runtime")
    data = verifier.plain(runtime / "Data")
    def raw(name):
        return verifier.plain(runtime / name).read_bytes()
    tables = {name: raw("Data/" + name) for name in ("MapInfos.rxdata","Tilesets.rxdata",
              "map_connections.dat","map_metadata.dat","encounters.dat","Scripts.rxdata","PluginScripts.rxdata")}
    index = loads(tables["MapInfos.rxdata"])
    audit_index(index, {p.name for p in data.iterdir() if MAPFILE.fullmatch(p.name)})
    audit_graph(loads(tables["map_connections.dat"]), index)
    metadata = loads(tables["map_metadata.dat"])
    need(type(metadata) is dict and len(metadata) == 372 and {4002,1074} <= metadata.keys(),
         "Unexpected compiled map metadata")
    palettes = loads(tables["Tilesets.rxdata"])
    opened = {}
    for mid, (_, width, height) in MAPS.items():
        map_raw = raw(f"Data/Map{mid}.rxdata")
        world = loads(map_raw)
        a = world.attrs
        need(world.name == "RPG::Map" and (a["@width"],a["@height"]) == (width,height)
             and a["@events"] == {} and a["@encounter_list"] == [], "Candidate map not empty/owned")
        slot = a["@tileset_id"]
        need(type(slot) is int and 0 < slot < len(palettes), "Invalid installed palette slot")
        pal = palettes[slot]
        need(pal.name == "RPG::Tileset" and pal.attrs["@id"] == slot and
             text(pal.attrs["@tileset_name"]) == "QA_Kalos_Win_Outside", "Wrong outdoor palette")
        opened[mid] = (sha(map_raw), slot)
    need(len({slot for _,slot in opened.values()}) == 1, "R12 shares no common outdoor palette")
    pbs = verifier.plain(runtime / "PBS")
    ledger = {p.name: sha(raw("PBS/" + p.name)) for p in sorted(pbs.iterdir()) if PBS.fullmatch(p.name)}
    need("map_connections.txt" in ledger, "Physical PBS graph missing")
    return {n: sha(b) for n,b in tables.items()}, opened, ledger


def run(exe, verifier_path):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("GITHUB_REF") == REF and
         os.getenv("GITHUB_REPOSITORY") == REPO, "Only the actual allowlisted hosted caller is supported")
    tmp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    workspace = Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
    local = Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    need(exe == tmp / "Blue-MapID-Lab-R12-991.exe" and
         verifier_path == workspace / "pinned-recipe/scripts/mapid_windows/deployment.py",
         "Unexpected runner/recipe path")
    spec = spec_from_file_location("exact_physical_deployment", verifier_path)
    verifier = module_from_spec(spec)
    spec.loader.exec_module(verifier)
    for p in (exe, verifier_path, local, tmp):
        verifier.all_parents(p)
    deployment = local / "BlueMapIDLabDeployment"
    need(not os.path.lexists(deployment) and not os.path.lexists(local / "BlueMapIDLabSetupCache"),
         "Build requires an empty throw-away installation/cache")
    proc = subprocess.run([str(exe),"--install"], cwd=tmp, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=3200, check=False)
    lines = proc.stdout.decode("utf-8", errors="replace").splitlines()
    if proc.returncode:
        # Do not dump arbitrary recipe/tool output or runner paths.
        print(f"KALOS_R12_991_INSTALLER_FAILED exit={proc.returncode} no_export=1", flush=True)
        raise ValueError("Exact build-only setup failed")
    need(f"MAPID_SETUP_EXE_INSTALL_OK revision={REV} scratch_removed=1" in lines and
         any(s.startswith("MAPID_SETUP_PHYSICAL_PORTABLE_READY maps=991 connections=110 ") for s in lines) and
         "MAPID_SETUP_RUNTIME_COMPILED_NO_QA maps=991 johto_edges=42 hoenn_records=4 "
         "unova_tables=1 kalos_doors=20 installed=0" in lines, "Missing actual compile/setup evidence")
    version = deployment / "versions" / REV
    verify_parent(verifier, version, rejected_stdout=lines)
    state = verifier.read_state(deployment)
    need(state and state["previous"] is None and
         state["current"] == {"revision": REV, "manifest_sha256": PIN}, "Unexpected installation state")
    tables, maps, pbs = read_controls(verifier, version)
    verify_parent(verifier, version)
    for mid, (digest, slot) in sorted(maps.items()):
        print(f"KALOS_R12_991_OWNED_MAP id={mid} slot={slot} sha256={digest} events=0 encounters=0")
    print("KALOS_R12_991_PROTECTED_HASHES", *(f"{k}={v}" for k,v in sorted({**tables,**pbs}.items())))
    print(OK, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("exe","verifier_path"):
        parser.add_argument(name, type=lambda s: Path(s).absolute())
    run(**vars(parser.parse_args()))
