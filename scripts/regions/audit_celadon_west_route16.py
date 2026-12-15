"""Read-only donor and POCO evidence for the missing Celadon west neighbor."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from audit import KANTO, ROOT, commands, inventory, json_file, load
from server.ruby_marshal import text

POCO = ROOT / "android/poco-20261214"
KNOWN_MAPS = {111, 114, 136, 137, 138, 139, 140, 141, 142, 143}
MISSING_PREVIEW = {136, 137, 138, 139, 140}


def clue(markup):
    return sorted(set(re.findall(r"\b(?:HM02|FLY|CUT|POKEFLUTE|SNORLAX|BICYCLE|pbCut|randommove)\b",
                                 markup, re.IGNORECASE)))


def out(source):
    infos, paths = inventory(source)
    if not KNOWN_MAPS <= infos.keys() or not KNOWN_MAPS <= paths.keys():
        raise ValueError("Known donor maps missing; no route activation allowed")
    manifest = json_file(KANTO)
    missing_catalog = sorted(MISSING_PREVIEW - {int(x) for x in manifest["maps"]})
    if set(missing_catalog) != MISSING_PREVIEW:
        raise ValueError("Donor availability differs from expected published base")
    music = (POCO / "overlay/Data/blue-kanto-music.txt").read_text(encoding="utf-8-sig")
    if "SCOPE\t372\tCELADON_CITY\t0" not in music.splitlines():
        raise ValueError("Unexpected Celadon native map identity")
    poco = json_file(POCO / "manifest.json")
    absent = not any("Map372.rxdata" in group for group in
                     (poco["overlay_sha256"], poco["protected_game_file_sha256"]))
    rows = []
    for s in (source / "PBS/map_connections.txt").read_text(encoding="utf-8-sig").splitlines():
        if s.strip().startswith("#") or not s.strip():
            continue
        a, side, offset, b, return_side, return_offset = (p.strip() for p in s.split(","))
        a, b = int(a), int(b)
        if {a, b} & KNOWN_MAPS:
            rows.append([a, side, int(offset), b, return_side, int(return_offset)])
    west = [line for line in rows if line[0]==114 and line[1]=="West" or line[3]==114 and line[4]=="West"]
    if len(west)!=1 or not ({west[0][0], west[0][3]} & MISSING_PREVIEW):
        raise ValueError("No uniquely signed Celadon west connection")
    body = {}
    for sid in sorted(KNOWN_MAPS):
        m = load(paths[sid])
        events = {}
        for eid, page, line, code in commands(m):
            obj = m.attrs["@events"][eid].attrs
            p = obj["@pages"][page-1].attrs
            event = events.setdefault(eid, {"name":text(obj["@name"]), "xy":[obj["@x"],obj["@y"]], "pages":{}})
            graphic = p["@graphic"].attrs
            pages = event["pages"]
            e = pages.setdefault(page, {"trigger":p["@trigger"], "through":p["@through"],
                           "graphic":text(graphic["@character_name"]), "transfers":[], "signatures":[]})
            k, args = code["@code"], code["@parameters"]
            if k==201 and len(args)>=6 and args[0]==0:
                e["transfers"].append(args[1:6])
            if k in (111,355,655):
                for obj in args:
                    try:
                        e["signatures"].extend(clue(text(obj)))
                    except (AttributeError, TypeError):
                        pass
            e["signatures"] = sorted(set(e["signatures"]))
        body[sid] = {"name":text(infos[sid].attrs["@name"]),
                     "size":[m.attrs["@width"],m.attrs["@height"]],
                     "tileset":m.attrs["@tileset_id"],
                     "sha256":sha256(paths[sid].read_bytes()).hexdigest(), "events":events}
    return {"poco_current_snapshot_has_city_body":not absent, "poco_city":372, "missing_catalog":missing_catalog,
            "celadon_west_donor_seam":west[0], "connections":rows, "donor":body,
            "source_only":True, "device_changed":False, "native_playtest":False, "active_transfers_added":0}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    r = out(args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(r, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("KANTO_CELADON_ROUTE16_SIGNED_SOURCE_ONLY",r["celadon_west_donor_seam"])
    for mid, d in r["donor"].items():
        print("MAP", mid, d["name"], d["size"], d["sha256"])
        for i, e in d["events"].items():
            for p, row in e["pages"].items():
                if row["transfers"] or row["signatures"]:
                    print(mid,i,p,e["xy"],row["graphic"],row["transfers"],row["signatures"])


if __name__=="__main__":
    main()
