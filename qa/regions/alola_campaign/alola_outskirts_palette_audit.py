"""Check the fused Alola Route 1 and the school exterior with genuine Kanto tiles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alola_route_outskirts_compose import (
    HEIGHT, WIDTH, compose, main_route, need, school
)
from server.ruby_marshal import loads


def route_collision(palette, art, layers, walls, facade):
    # The main-ascent verifier assumes top tiles always have priority 0. The
    # restored Center deliberately draws an overlapping roof. Follow the map
    # layer stack there, while still checking every blocked/walkable cell.
    from struct import unpack_from
    from alola_route_outskirts_compose import outskirts, translate
    source = main_route.PALETTE_HASHES
    need(sha256(art).hexdigest()==source["art"],"wrong verified Kanto Outside PNG")
    for tag,digest in source.items():
        if tag!="art":
            need(sha256(palette.attrs[tag].data).hexdigest()==digest,"wrong Outside table: "+tag)
    def entry(attr,tile):
        values = palette.attrs[attr].data
        need(20+2*(tile+1)<=len(values),f"tile {tile} outside {attr}")
        return unpack_from("<H",values,20+2*tile)[0]
    need(entry("@terrain_tags", main_route.TALL)==2 and
         entry("@terrain_tags", main_route.WATER)==7, "grass/sea terrain meanings changed")
    fx,fy=translate(facade)
    facade_tiles={(fx+x,fy+y):tile for y,row in enumerate(outskirts.HOUSE) for x,tile in enumerate(row)}
    priority_cells=set()
    for i,stack in enumerate(zip(*layers,strict=True)):
        pos=(i%WIDTH,i//WIDTH)
        need(not stack[2],"unexpected extra overlay")
        for t in filter(None,stack):
            need(t==main_route.WATER or 384<=t<384+8*502, f"unknown tile {t} at {pos}")
        allowed=True
        for tile in reversed(stack):
            if not tile:
                continue
            priority=entry("@priorities",tile)
            flags=entry("@passages",tile)&15
            need(flags in (0,15),f"unsupported directional collision at {pos} tile {tile}")
            if priority:
                need(facade_tiles.get(pos)==tile,
                     f"unexpected elevated tile at {pos}: {tile}/{priority}")
                priority_cells.add(pos)
            if flags==15:
                allowed=False
                break
            if not priority:
                break
        need(allowed==(pos not in walls),f"collision mismatches authored mask at {pos}: {stack}")
    need(priority_cells,"expected real elevated Center roof not detected")
    return len(priority_cells)


def audit(reference, frlg):
    def doc(name):
        return json.loads((reference/name).read_text(encoding="utf8"))
    yard = doc("alola_trainers_school_layout.json")
    outside = doc("alola_outskirts_school_approach_layout.json")
    route_layers, route_walls, seals = compose(doc("alola_route01_layout.json"),outside,yard)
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
    roof = route_collision(palette,art,route_layers,route_walls,outside["center_facade"])
    school.audit_palette(frlg,tilesets,slot,yard,yard_layers,yard_walls)
    serial = dict(route=sha256(school.map_bytes({"size":[WIDTH,HEIGHT]},route_layers,slot)).hexdigest(),
                  yard=sha256(school.map_bytes(yard,yard_layers,slot)).hexdigest())
    print("ALOLA_AL01R_KANTO_OUTSIDE_PAIR_AUDIT_OK",json.dumps({
        "map_ids":[6010,6030], "route_cells":WIDTH*HEIGHT, "yard_cells":yard["size"][0]*yard["size"][1],
        "palette":"Kanto Outside", "external_caps_closed":len(seals), "elevated_center_tiles":roof,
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
