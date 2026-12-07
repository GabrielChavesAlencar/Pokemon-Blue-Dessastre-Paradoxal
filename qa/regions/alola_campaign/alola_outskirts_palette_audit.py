"""Check the fused Alola Route 1 and the school exterior with genuine Kanto tiles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_route_outskirts_compose import (
    HEIGHT, WIDTH, compose, main_route, need, school
)
from server.ruby_marshal import loads


def audit(reference, frlg):
    def doc(name):
        return json.loads((reference/name).read_text(encoding="utf8"))
    yard = doc("alola_trainers_school_layout.json")
    route_layers, route_walls, seals = compose(doc("alola_route01_layout.json"),
        doc("alola_outskirts_school_approach_layout.json"),yard)
    yard_layers, yard_walls = school.geometry(yard)

    read=lambda rel: main_route.read(frlg,rel)
    index = loads(read("Data/MapInfos.rxdata"))
    need(5 in index and not ({6010,6030}&set(index)), "wrong donor or donor owns an Alola ID")
    donor = loads(read("Data/Map005.rxdata")).attrs
    slot = donor["@tileset_id"]
    tilesets = loads(read("Data/Tilesets.rxdata"))
    need(type(slot) is int and 0<slot<len(tilesets),"invalid Kanto Outside palette slot")
    palette = tilesets[slot]
    need(palette.attrs["@tileset_name"] == b"Outside" and
         palette.attrs["@autotile_names"][0] == b"Sea","unverified Outside/Sea names")
    art = read("Graphics/Tilesets/Outside.png")
    sea = read("Graphics/Autotiles/Sea.png")
    need(sha256(sea).hexdigest()=="abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0",
         "Kanto Sea bytes differ")
    main_route.audit_real_sheet(palette,art,route_layers,route_walls,[WIDTH,HEIGHT])
    school.audit_palette(frlg,tilesets,slot,yard,yard_layers,yard_walls)
    serial = dict(route=sha256(school.map_bytes({"size":[WIDTH,HEIGHT]},route_layers,slot)).hexdigest(),
                  yard=sha256(school.map_bytes(yard,yard_layers,slot)).hexdigest())
    print("ALOLA_AL01R_KANTO_OUTSIDE_PAIR_AUDIT_OK",json.dumps({
        "map_ids":[6010,6030], "route_cells":WIDTH*HEIGHT, "yard_cells":yard["size"][0]*yard["size"][1],
        "palette":"Kanto Outside", "external_caps_closed":len(seals),
        "route_bytes_sha256":serial["route"], "yard_bytes_sha256":serial["yard"],
        "installed":False, "engine_played":False, "doors_opened":False
    },sort_keys=True))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference",type=Path,required=True)
    parser.add_argument("--frlg",type=Path,required=True)
    opts=parser.parse_args()
    audit(opts.reference.resolve(strict=True),opts.frlg.resolve(strict=True))


if __name__=="__main__":
    main()
