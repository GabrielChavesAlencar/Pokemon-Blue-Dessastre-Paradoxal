"""HR05b: build all six generated Hoenn terrains, without linking campaign events."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys

from compose_audit import sha
from geometry_compose import serialize
from hoenn_lab_author_stage import run as mount_author, put
from hoenn_lab_inventory import QA, ROOT
from hoenn_lab_projection import gitblob
from projection import map_file
from verify_fixture import loads, require

import hoenn_h11_routes as routes
import hoenn_h12_pyre as pyre
import hoenn_h14_dive as dive
from pilot_hoenn import open_tile, ruby

EXPECTED = {140:2130, 142:2132, 164:2149, 196:2164, 256:2201, 264:2208}
TITLE = pyre.ADDITIONS | dive.SHIP_NAMES | {196: routes.SLAB_NAME, 256: dive.ROUTE105_NAME}


def r105_floor_fragment(world, width, height):
    area = width * height
    cells = [444] * area + [0] * (area * 2)
    for x, y in route105_floor():
        cells[x + y * width] = 387
    table = struct.pack("<5I", 3, width, height, 3, len(cells))
    world.attrs["@data"].data = table + struct.pack(f"<{len(cells)}H", *cells)
    world.attrs.update({"@width": width, "@height": height, "@events": {}})


route105_floor = dive.route105_floor


def inspect_source(rows):
    modules = {}
    for r in rows:
        path = ROOT / r["builder"]
        source = path.read_bytes()
        if gitblob(source) != r["builder_blob"] and sys.platform == "win32":
            # Hosted Windows checkout may write CRLF for a text blob stored
            # as LF. Normalize only this sanctioned text conversion, then
            # enforce the same exact blob digest used on Linux.
            source = source.replace(b"\r\n", b"\n")
        require(gitblob(source) == r["builder_blob"], "generator bytes changed: " + r["builder"])
        fn = {n.name:n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}
        require(r["function"] in fn, "missing generator function")
        modules[path.name] = fn
    current = {n.name: n for n in ast.parse(Path(__file__).read_bytes()).body if isinstance(n, ast.FunctionDef)}
    route105 = modules["hoenn_h14_dive.py"]["route105_overlay"]
    body = route105.body
    start = next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and
                 isinstance(n.targets[0], ast.Name) and n.targets[0].id == "area")
    expected = current["r105_floor_fragment"].body
    require([ast.dump(x) for x in body[start:start + len(expected)]] == [ast.dump(x) for x in expected],
            "R105 terrain fragment differs from original builder")
    dimensions = body[start-1].test
    require(isinstance(dimensions, ast.Compare) and isinstance(dimensions.ops[0], ast.NotEq),
            "R105 source dimension predicate changed")
    return ast.literal_eval(dimensions.comparators[0])


def run(scratch, out):
    require(not scratch.exists() and not out.exists(), "refuse to replace prior stage")
    cand = json.loads((QA/"hoenn_lab_candidate.json").read_text(encoding="utf-8"))
    mapping = {r["source_id"]:r["id"] for r in cand["maps"]}
    rows = [r for r in cand["maps"] if r["origin"] == "generated"]
    require({r["source_id"]:r["id"] for r in rows} == EXPECTED and
            len(mapping) == len(set(mapping.values())) == 211 and TITLE.keys() == EXPECTED.keys(),
            "generated destination changed")
    dims = inspect_source(rows)
    require(dims == (150, 80), "unexpected generated map dimensions")
    mount_author(scratch, scratch/"author-report.json")
    stage = scratch/"terrain"
    report = json.loads((scratch/"author-report.json").read_text(encoding="utf-8"))
    stock = {rel:sha((stage/rel).read_bytes()) for rel in report["stage_sha256"]}
    require(stock == report["stage_sha256"], "205-map stage drift")
    index_path = stage/"Data/MapInfos.rxdata"
    original_index = loads(index_path.read_bytes())
    palettes = loads((stage/"Data/Tilesets.rxdata").read_bytes())
    require(0 < 9 < len(palettes) and palettes[9].attrs["@tileset_name"] == b"Boat",
            "original stock Boat palette not found")
    read = lambda rel: (stage/rel).read_bytes()
    world = lambda source: loads(read("Data/" + map_file(mapping[source])))
    tile = lambda source: world(source).attrs["@tileset_id"]

    def build():
        # H12's two exact terrain constructor invocations; the full overlay's
        # event prerequisites are not supplied in this isolated terrain stage.
        safari = pyre.build_map(pyre.SAFARI_ROOM, tile(206), {"#":782,".":504})
        trail = pyre.build_map(pyre.TRAIL, tile(134), {"#":1049,".":385,"g":421})
        slab = routes.build_slab(mapping, tile(routes.CAVE_PALETTE))
        ships = dive.ship_layouts(read, mapping)
        under = world(259)
        r105_floor_fragment(under, *dims)
        return {140:safari,142:trail,164:ships[164],196:slab,256:under,264:ships[264]}

    worlds, replay = build(), build()
    require(worlds.keys() == replay.keys() == EXPECTED.keys(), "not all six builders ran")
    combined = deepcopy(original_index)
    order = max(m.attrs["@order"] for m in combined.values())
    recorded = {}
    anchors = {140: ((9,6),(9,10),(9,11)),
               142: ((1,9),(12,4),(24,11),(30,13)),
               196: (routes.INSIDE_DOOR, routes.INSIDE_LANDING, routes.SUNNY_DAY)}
    for seq, source in enumerate(sorted(worlds), start=1):
        dest = mapping[source]
        require(dest not in combined, "builder destination already occupied")
        m = worlds[source]
        a = m.attrs
        palette = palettes[a["@tileset_id"]]
        require(all(open_tile(m, palette, *xy) for xy in anchors.get(source, ())),
                f"builder did not yield expected walkable anchors: {source}")
        event_count = len(a["@events"])
        for copy in (m, replay[source]):
            copy.attrs["@events"] = {}
            copy.attrs["@encounter_list"] = []
            copy.attrs["@autoplay_bgm"] = copy.attrs["@autoplay_bgs"] = False
        blob = serialize(m)
        require(blob == serialize(replay[source]) and loads(blob) == m,
                f"generated map is not deterministic or portable: {source}")
        combined[dest] = ruby("RPG::MapInfo", name=TITLE[source], parent_id=0,
                             order=order+seq, expanded=False, scroll_x=0, scroll_y=0)
        rel = "Data/" + map_file(dest)
        put(stage, rel, blob)
        require((stage/rel).read_bytes() == blob, "generated file write mismatch")
        recorded[source] = {"map_id":dest, "size":[a["@width"],a["@height"]],
                            "palette":a["@tileset_id"], "sha256":sha(blob),
                            "builder_events_not_imported":event_count}
    index_path.write_bytes(serialize(combined))
    verified = loads(index_path.read_bytes())
    keep = stock.keys() - {"Data/MapInfos.rxdata"}
    require(len(verified) == 207 + 211 and set(verified) - set(original_index) == set(EXPECTED.values()) and
            all(verified[k] == v for k,v in original_index.items()) and
            all(sha((stage/rel).read_bytes()) == stock[rel] for rel in keep),
            "generated terrains changed a source or stock map")
    marker = "MAPID_HOENN_HR05B_211_TERRAINS_WITH_SIX_BUILDERS_OK"
    result = {"marker":marker, "author_staged":205, "generated_staged":recorded,
              "stock_maps_preserved":207, "combined_index_sha256":sha(index_path.read_bytes()),
              "route_105_surface_dimensions_inert":[world(107).attrs["@width"],world(107).attrs["@height"]],
              "route_105_surface_rewritten":False, "generated_maps_linked_or_played":False,
              "events_imported":False, "release_approved":False}
    with out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print(marker, "author=205 generated=6 total=211 stock=207")


if __name__ == "__main__":
    run(*(Path(p) for p in sys.argv[1:]))
