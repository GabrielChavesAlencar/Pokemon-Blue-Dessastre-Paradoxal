"""Assemble the complete B01c recipe as detached scratch maps and inert inputs."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import galar_b01c_corridor as c
import galar_b01c_postwick_route01_seam as leg1
import galar_b01c_route01_wedgehurst_seam as leg2
import galar_b01c_wedgehurst_station_doors as hall
import galar_postwick_pilot as p
import galar_route01 as r
import galar_wedgehurst as w
import galar_wedgehurst_station as s

IDS = (7000,7011,7001,7023)
RUNS = [47312063105,47316945611,47317599733]
RECORDS = [leg1.RECORD,leg2.RECORD]
LINES = leg1.LINE + leg2.LINE
MARKER = "MAPID_GALAR_B01C_COMBINED_DETACHED_FOUR_MAPS_OK"
CAPS = [[7000,0,18],[7001,19,0],[7023,14,3],[7023,4,8],[7023,22,8]]
EXPECTED_EDITS = {(7000,25,0,0),(7011,14,25,0),(7011,17,0,0),(7001,16,29,0)}


def sha(raw):
    return sha256(raw).hexdigest()


def docs():
    return (c.read_doc("galar_b01c_combined_recipe.json"),c.read_doc("galar_b01c_postwick_route01_seam.json"),
            c.read_doc("galar_b01c_route01_wedgehurst_seam.json"),
            c.read_doc("galar_b01c_wedgehurst_station_doors.json"))


def contract(plan,door_plan):
    mapped = hall.verify(door_plan)
    p.check(mapped["active_events"] == mapped["active_warps"] == 0 and mapped["candidate_directional_records"] == 2,
            "the station input is not inert")
    actions = [{"from":r["from"],"x":r["cap"][0],"y":r["cap"][1],
                "approach":r["approach"],"look":r["look"],"command":r["commands"][0][1]}
               for r in door_plan["doors"]]
    exact = {"schema":"blue-mapid-galar-b01c-combined-detached-v1","ids":list(IDS),
             "scratch_only":True,"enabled_in_product":False,"records":RECORDS,
             "actions":actions,"gate_open_in_product":False,"shops":False,"train":False,
             "starter_story":False,"saves":False,"keep_closed":CAPS,"prerequisite_runs":RUNS}
    p.check(plan == exact and all(plan[k] is False for k in
            ("enabled_in_product","gate_open_in_product","shops","train","starter_story","saves")),
            "combined fixture leaks a branch, service, save or altered link")
    return actions


def project(plan,one,two,door_plan,layouts,base):
    actions = contract(plan,door_plan)
    fixtures,_ = c.fixtures(layouts)
    p.check(set(base) == set(IDS),"the simultaneous corridor has a missing or foreign map")
    alpha,proof_a = leg1.project(one,layouts,{mid:base[mid] for mid in leg1.IDS})
    beta,proof_b = leg2.project(two,layouts,{mid:base[mid] for mid in leg2.IDS})
    p.check(proof_a["candidate_connection"] == RECORDS[0] and proof_b["candidate_connection"] == RECORDS[1],
            "individual proofs disagree with the combined records")

    patches = {}
    for proof,maps in ((proof_a,alpha),(proof_b,beta)):
        for edit in proof["maps_changed"]:
            mid = edit["id"]
            point = tuple(edit["xy_layer"])
            key = mid,*point
            p.check(key not in patches and mid in maps and edit["proposed_sha256"] == sha(maps[mid]),
                    "overlapping or unreviewed corridor edit")
            patches[key] = edit["before"],edit["after"]
    p.check(set(patches) == EXPECTED_EDITS,"the on-disk proposal would edit outside the four expected tiles")

    result = {}
    receipt = {}
    for mid in IDS:
        w0,h0,authored,_,_,_ = fixtures[mid]
        original = p.loads(base[mid])
        meta = original.attrs
        palette = meta["@tileset_id"]
        p.check(type(palette) is int and palette > 0 and original.name == "RPG::Map" and
                base[mid] == p.map_bytes(w0,h0,authored,palette),"sealed base differs from the pinned authored layout")
        cells = list(authored)
        used = []
        for (owner,x,y,layer),(was,new) in patches.items():
            if owner != mid:
                continue
            i = y*w0+x+layer*w0*h0
            p.check(layer == 0 and cells[i] == was and new == 490,"unowned terrain delta")
            cells[i] = new
            used.append([x,y,layer])
        raw = p.map_bytes(w0,h0,cells,palette)
        meta_after = p.loads(raw).attrs
        p.check(meta_after["@events"] == {} and meta_after["@encounter_list"] == [] and
                all(meta_after[k] == v for k,v in meta.items() if k != "@data"),
                "event, encounter, palette or audio mutation outside the seam pair")
        p.check(mid != 7023 or base[mid] == raw,"hall collision or layout changed")
        result[mid] = raw
        receipt[mid] = {"before":sha(base[mid]),"after":sha(raw),"changed_xyz":used}
    p.check(all((x,y) in fixtures[mid][4] and (mid,x,y,0) not in patches for mid,x,y in CAPS),
            "forested branch, R02, train or services no longer sealed")
    p.check(all((row["from"],row["x"],row["y"],0) not in patches for row in actions),
            "an action port must not change the walking blocker")
    evidence = {"marker":MARKER,"phase":"detached_combined_static","maps":receipt,
                "candidate_records":RECORDS,"station_events_proposed":2,"station_events_active":0,
                "same_corridor_intent":[7000,7011,7001,7023,7001,7011,7000],"closed_caps":len(CAPS),
                "windows_native":False,"production_links":0,"saves":0,"prerequisite_runs":RUNS}
    return result,actions,evidence


def stage(game,output):
    game = game.resolve(strict=True)
    output = output.resolve()
    p.check(not os.path.lexists(output) and output.parent.is_dir() and
            not output.is_relative_to(game) and not game.is_relative_to(output),
            "cannot stage into the game or a non-new output folder")
    layout = c.layouts()
    s.validate_ids(c.read_doc("extended_registry.json"),c.read_doc("galar_lab_candidate.json"))
    relative = ("Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/map_connections.dat")
    base_hashes = {f:sha(p.safe_file(game,f,8_000_000)) for f in relative}
    graph = p.loads(p.safe_file(game,"Data/map_connections.dat",8_000_000))
    p.check(isinstance(graph,list) and all(isinstance(row,list) and len(row) == 6 and
            not set(IDS)&{row[0],row[3]} for row in graph),"existing graph already touches the four Galar candidates")
    # Scratch only; each independent builder checks its own exclusive ID,
    # remains sealed, and resolves the authenticated Kanto atlas.
    with TemporaryDirectory(prefix=".galar-four-maps-",dir=output.parent) as temp:
        work = Path(temp)
        stages = ((7000,p),(7011,r),(7001,w),(7023,s))
        base = {}
        for mid,mod in stages:
            that = work/str(mid)
            mod.stage(game,that,layout[mid])
            base[mid] = (that/f"Map{mid}.rxdata").read_bytes()
        outside = [p.loads(base[mid]).attrs["@tileset_id"] for mid in (7000,7011,7001)]
        p.check(len(set(outside)) == 1 and p.loads(base[7023]).attrs["@tileset_id"] not in outside,
                "unexpected atlas split between connected exterior and interior")
        files,actions,proof = project(*docs(),layout,base)
        p.check(all(sha(p.safe_file(game,f,8_000_000)) == h for f,h in base_hashes.items()),
                "the original graph, index or atlas changed while preparing detached output")
        out = work/"result"
        out.mkdir()
        for mid,raw in files.items():
            (out/f"Map{mid}.rxdata").write_bytes(raw)
        (out/"PROPOSED_GALAR_OPENING_CONNECTIONS.txt").write_bytes(LINES)
        (out/"PROPOSED_STATION_ACTIONS.json").write_text(json.dumps(actions,indent=2)+"\n",encoding="utf-8")
        (out/"combined-receipt.json").write_text(json.dumps(proof,indent=2)+"\n",encoding="utf-8")
        out.rename(output)
    return proof


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: galar_b01c_combined.py <immutable Kanto Lab> <new detached output>")
    print(json.dumps(stage(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
