"""Detached exact-source import/round-trip, never an installer or gameplay run."""
import ast
from collections import deque
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PINS = json.loads((ROOT / "kalos_two_rewards_portability.json").read_text())


def need(ok, message):
    if not ok:
        raise ValueError(message)


def get(url_parts, target):
    url = "https://raw.githubusercontent.com/" + "/".join(url_parts)
    subprocess.run(["curl", "--proto", "=https", "--tlsv1.2", "-fsS", "--retry", "2",
                    "--max-time", "35", "--max-filesize", "2500000", url, "-o", str(target)],
                   check=True, timeout=68)


def fetch_sources(work):
    for name, group in PINS["sources"].items():
        for rel, expected in group["files"].items():
            p = work / name / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            get((group["repository"], group["revision"], rel), p)
            content = p.read_bytes()
            gid = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
            need(gid == expected and len(content) <= 2_500_000, f"pin drift: {rel}")
    for rev in PINS["absent"]:
        for rel in ("scripts/regions/KalosLostHotel.rb", "scripts/regions/KalosUnknownDungeon.rb"):
            url = f"https://raw.githubusercontent.com/{PINS['project']}/{rev}/{rel}"
            cmd = ["curl", "--proto", "=https", "--tlsv1.2", "-sS", "--max-time", "25",
                   "--max-filesize", "8000", "-o", "/dev/null", "-w", "%{http_code}", url]
            answer = subprocess.run(cmd, capture_output=True, check=True, text=True, timeout=30)
            need(answer.stdout == "404", f"unexpected file response in pinned delivery revision {rev}: {rel}")


def verified_imports(candidate):
    sys.path[:0] = [str(candidate / "scripts/regions"), str(candidate)]
    import kalos_lost_hotel as hotel
    import kalos_unknown_dungeon as cave
    import kalos_opening_terrain as terrain
    import build_johto_events as events
    import stage
    import server.ruby_marshal as marshal
    for m in (hotel, cave, terrain, events, stage, marshal):
        need(Path(m.__file__).resolve().is_relative_to(candidate), "aliased builder import")
    return hotel, cave, terrain, events, stage, marshal


def reachable(start, cells):
    need(start in cells, "sealed standing cell")
    seen, pending = {start}, deque([start])
    while pending:
        x, y = pending.popleft()
        for p in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            if p in cells and p not in seen:
                seen.add(p)
                pending.append(p)
    return seen


def layout_ports(layout):
    return [{"target": destination, **entry} for destination, entry in layout["links"].items()]


def gate_witness(place, condition, trigger, page, callback):
    callback(page)
    ops = [x.attrs for x in page.attrs["@list"]]
    need([o["@code"] for o in ops] == [111, 201, 0, 411, 355, 0, 412, 0]
         and ops[0]["@parameters"] == [12, condition]
         and ops[1]["@parameters"][1:4] == list(trigger) and ops[1]["@indent"] == 1
         and ops[4]["@indent"] == 1, f"source gate lost its condition: {place}")


def prove(work):
    manifest = json.loads((work / "catalog/qa/mapid_lab/kalos_lab_candidate.json").read_text())
    by_symbol = {q["symbol"]: q for q in manifest["maps"]}
    ids = {k: v["id"] for k, v in by_symbol.items()}
    receipt = (work / "boundary/qa/mapid_lab/android_integrated_compile_receipt.py").read_text()
    authored_terrains = (work / "boundary/qa/mapid_lab/kalos_lab_windows_terrains.py").read_text()
    need(re.search(r"^KALOS_OPENING = frozenset\(range\(5000, 5011\)\)$", receipt, re.M)
         and 'not obj.attrs["@events"] and not obj.attrs["@encounter_list"]' in authored_terrains,
         "pinned delivery isolation differs")
    name_ids = {"LOST_HOTEL_SUL":5095, "LOST_HOTEL_NORTE":5094, "R16":5125,
                "GRUTA_DESCONHECIDA":5059, "VILA_POKEMON":5160}
    need(all(ids[k] == v and v not in range(5000,5011) for k,v in name_ids.items()),
         "expected non-opening reserved roles changed")
    candidate = work / "candidate"
    hotel, cave, terrain, ev, stage, marshal = verified_imports(candidate)
    # Supply disposable outer layout buffers only to run the exact two interior
    # layout functions. No outer buffer is checked in, mounted or used as proof.
    r15 = terrain.Terrain(45, 30).layout()
    r16 = terrain.Terrain(45, 30).layout()
    r15["links"] = {"R16": {}, "LAVERRE_CENTRO": {}}
    r16["links"] = {"R15": {}}
    town = terrain.Terrain(35, 23).layout()
    town["links"] = {"R20": {}}
    inside_hotel = hotel.layouts({"R15": r15, "R16": r16})
    inside_cave = cave.layouts({"VILA_POKEMON": town})

    exact = {
        "LOST_HOTEL_SUL": (inside_hotel["LOST_HOTEL_SUL"], 3602, (16,4), b"HOTEL_FLING",
                           b"BlueKalosLostHotel.fling(get_self)"),
        "GRUTA_DESCONHECIDA": (inside_cave["GRUTA_DESCONHECIDA"], 6101, (12,6), b"KALOS_UNKNOWN_MEWTWO",
                              b"BlueKalosUnknownDungeon.interact"),
    }
    guards = []
    for name, (spec, slot, point, label, call) in exact.items():
        row = by_symbol[name]
        data = spec["local_tile_slots"]
        digest = hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()
        need(digest == row["geometry_sha256"] and spec["kanto_map_role"] == row["palette_role"]
             and len(data) == row["height"] and all(len(line) == row["width"] for line in data),
             "exact reviewed geometry does not survive this isolated import")
        floor = {(x, y) for y, line in enumerate(data) for x, cell in enumerate(line)
                 if tuple(cell) == terrain.INDOOR["floor"]}
        obj = ev.ruby("RPG::Map", events={})
        ports = layout_ports(spec)
        if name == "LOST_HOTEL_SUL":
            hotel.bind(obj, name, floor, ports, "", None)
        else:
            cave.bind(obj, name, floor, ports, "", ids, reachable)
        rows = obj.attrs["@events"]
        round_trip = marshal.loads(stage.serialize(rows, ev.EVENT_CLASSES))
        actor = round_trip[slot].attrs
        page = actor["@pages"][0].attrs
        ops = [entry.attrs for entry in page["@list"]]
        need((actor["@id"], (actor["@x"], actor["@y"]), actor["@name"]) == (slot, point, label)
             and page["@trigger"] == 0 and [o["@code"] for o in ops] == [355, 0]
             and ops[0]["@parameters"] == [call], "exact Action command not preserved")
        occupied = {(e.attrs["@x"], e.attrs["@y"]) for e in rows.values()}
        stand = tuple(ports[0]["standing"])
        reachable_floor = reachable(stand, floor - occupied - {tuple(ports[0]["trigger"])})
        near = sorted({(point[0]+dx,point[1]+dy) for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))} & reachable_floor)
        need(near, "authored role floor has no approach to target Action")
        guards.append((name,slot,len(reachable_floor),near))

    gate_witness("Hotel south", b"BlueKalosLostHotel.south_open?", (5095,11,15),
                 ev.event_page(warp=(5095,11,15), touch=True), lambda page: hotel.gate(page, "south"))
    gate_witness("Unknown Dungeon", b"BlueKalosUnknownDungeon.door_open?", (5059,12,16),
                 ev.event_page(warp=(5059,12,16), touch=True), cave.gate)

    original_pbs = work / "base"
    result = hotel.fragments(original_pbs, ids)
    need(set(result) == {*hotel.PBS_NAMES, hotel.RUNTIME} and
         set(cave.fragments(original_pbs)) == {cave.RUNTIME}, "fragment footprint changed")
    need(ast.literal_eval(repr(result[hotel.RUNTIME])) ==
         (candidate / "scripts/regions/KalosLostHotel.rb").read_bytes(),
         "wrong hotel runtime fragment")
    entries = result[hotel.PBS_NAMES[0]].decode()
    need(re.findall(r"^\[(\d+)\]$", entries, re.M) == ["5094","5095"] and
         len(re.findall(r"^\[BLUE_KALOS_HOTEL_PUNK_[MF],", result[hotel.PBS_NAMES[2]].decode(), re.M)) == 3,
         "unexpected encounter/trainer scope")
    workspace = work / "closed-ruby"
    workspace.mkdir()
    program = """
ARGV.each { |script| require File.expand_path(script) }
abort if BlueKalosLostHotel.ready? || BlueKalosLostHotel.hotel_open? || BlueKalosLostHotel.south_open?
abort if BlueKalosUnknownDungeon.ready? || BlueKalosUnknownDungeon.door_open?
abort if defined?(BlueKalosRoute12Surf)
puts 'KALOS_TWO_REWARDS_RUBY_IMPORT_CLOSED_OK markers_created=0 runtime_boot=false'
"""
    command = ["ruby", "--disable-gems", "-e", program]
    scripts = [str(candidate / "scripts/regions" / file) for file in ("KalosLostHotel.rb", "KalosUnknownDungeon.rb")]
    for order in (scripts, scripts[::-1]):
        subprocess.run(command + order, cwd=workspace, check=True, timeout=15)
    for report in guards:
        print("KALOS_TWO_REWARDS_ACTION", *report, flush=True)
    print("KALOS_TWO_REWARDS_PORTABILITY_OK reserved_interiors=2 action_roundtrips=2 "
          "guard_page_roundtrips=2 hotel_pbs_fragments=3 ruby_import_orders=2 "
          "mounted_events=0 old_gates_open=false denied_r12_loaded=false")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="kalos-two-rewards-detached-") as root:
        fetch_sources(Path(root))
        prove(Path(root))
