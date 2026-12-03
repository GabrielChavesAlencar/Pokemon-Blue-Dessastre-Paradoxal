"""Prove the Kalos door layer fits the frozen 990-map composition."""
import json
import os
from pathlib import Path
import sys

from integrated_gate_a import sha
from integrated_gate_b import verified
from integrated_gate_b_regions import MARKER as BASE_MARKER
from kalos_lab_windows_opening_doors import IDS, stage
from kanto_remap_audit import ROOT, need
from projection import map_file
from verify_fixture import loads

MARKER = "MAPID_INTEGRATED_IB04K_20_DOORS_MATCH_990_MAP_COMPOSITION"


def run(tmp, source):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("GITHUB_REF") == "refs/heads/feature/mapid-windows-integrado" and
         tmp == Path(os.environ["RUNNER_TEMP"]).resolve() and
         source == (ROOT / "kalos-provenance").resolve(),
         "outside integrated Windows QA")
    return stage_verified(tmp, source)


def stage_verified(tmp, source):
    receipt = json.loads((tmp / "blue-mapid-ib02.json").read_text(encoding="utf-8"))
    need(receipt["marker"] == BASE_MARKER and receipt["maps_indexed"] == 990 and
         receipt["kalos_terrain_only"], "wrong integrated source receipt")
    whole = tmp / "blue-mapid-ib02-stage"
    hashes = receipt["staged_sha256"]
    infos = loads(verified(whole, "Data/MapInfos.rxdata", hashes["Data/MapInfos.rxdata"]))
    palettes = loads(verified(whole, "Data/Tilesets.rxdata", hashes["Data/Tilesets.rxdata"]))
    need(len(infos) == 990 and IDS <= infos.keys(), "wrong combined index")
    doors = tmp / "blue-mapid-ib04k-doors"
    frlg = (ROOT / ".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    dh, cfg = stage(ROOT / "game", source, frlg, doors)
    import kalos_opening_bundle as bundle

    own_palettes = loads(verified(doors, "Data/Tilesets.rxdata", dh["Data/Tilesets.rxdata"]))
    original = tmp / "blue-mapid-ib02-kalos"
    original_palettes = loads((original / "Data/Tilesets.rxdata").read_bytes())
    edges = {(d["source"], d["event"]): d for d in cfg["doors"]}
    need(len(edges) == 20 and set(cfg["ids"]) == IDS and set(cfg["journey"]) == IDS and
         len(cfg["journey"]) == 21, "Kalos opening contract differs")
    need(set(zip(cfg["journey"], cfg["journey"][1:])) ==
         {(d["source"], d["destination"]) for d in edges.values()}, "unverified opening itinerary")
    result = {}
    overlay = tmp / "blue-mapid-ib04k-overlay"
    overlay.mkdir()
    for mid in sorted(IDS):
        rel = "Data/" + map_file(mid)
        raw = verified(whole, rel, hashes[rel])
        joined = loads(raw)
        isolated = loads(verified(doors, rel, dh[rel]))
        initial = loads((original / rel).read_bytes())
        events = isolated.attrs.pop("@events")
        need(not initial.attrs.pop("@events") and not joined.attrs["@events"],
             "opening composition already has events")
        own_id = isolated.attrs.pop("@tileset_id")
        initial_id = initial.attrs.pop("@tileset_id")
        joined_id = joined.attrs["@tileset_id"]
        contract = receipt["kalos_palette_slots"]
        need(joined_id == contract.get(str(initial_id), initial_id),
             "integrated palette slot differs")
        authored_palette = dict(own_palettes[own_id].attrs)
        mounted_palette = dict(palettes[joined_id].attrs)
        authored_palette.pop("@id")
        mounted_palette.pop("@id")
        need(own_palettes[own_id].attrs == original_palettes[initial_id].attrs and
             authored_palette == mounted_palette, "Kalos passability or palette changed")
        need(isolated == initial and all(joined.attrs[k] == v for k,v in initial.attrs.items()
                 if k != "@events") and set(joined.attrs) == set(initial.attrs) | {"@events","@tileset_id"},
             "Kalos geometry or map properties differ")
        need(set(events) == {eid for n,eid in edges if n == mid}, "unexpected event inventory")
        for eid, event in events.items():
            d = edges[mid,eid]
            (page,) = event.attrs["@pages"]
            ops = [(c.attrs["@code"],c.attrs["@parameters"]) for c in page.attrs["@list"]]
            need(event.attrs["@id"] == eid and [event.attrs["@x"],event.attrs["@y"]] == d["threshold"] and
                 page.attrs["@trigger"] == 1 and d["destination"] in IDS and
                 ops == [(201,[0,d["destination"],*d["arrival"],d["direction"],0]),(0,[])],
                 "door is not the exact authored Player Touch")
        joined.attrs["@events"] = events
        body = bundle.serialize(joined,bundle.EVENT_CLASSES)
        need(loads(body) == joined, "event projection failed Ruby data roundtrip")
        with (overlay / map_file(mid)).open("xb") as out:
            out.write(body)
        result[rel] = {"original_sha256":sha(raw),"projected_sha256":sha(body),"palette_id":joined_id}
    config_rel = "Data/blue-mapid-klr04-config.dat"
    config = verified(doors, config_rel, dh[config_rel])
    with (overlay / "config.dat").open("xb") as out:
        out.write(config)
    proof = {"marker":MARKER,"opening_maps":len(result),"doors":len(edges),
             "maps":result,"config_sha256":sha(config),"native_traversals":0,"modified_integrated_files":0}
    with (tmp / "blue-mapid-ib04k-preflight.json").open("x",encoding="utf-8") as out:
        json.dump(proof,out,indent=2)
    print(MARKER,"doors=20 maps=11 native=0",flush=True)


if __name__ == "__main__":
    run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
