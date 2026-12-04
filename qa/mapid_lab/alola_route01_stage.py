"""Original Route 1 terrain stage (main ascent only). No live transfers."""
import argparse
from collections import deque
import json
import os
from pathlib import Path
import struct

from alola_iki_stage import HERE, ROOT, PALETTE_HASHES, STAIRS, read, need
from server.ruby_marshal import RubyData, RubyObject, loads

ID = 6010
G, D, TALL, TREE, WATER, CLIFF = 385, 490, 390, 859, 48, 1171


def layout():
    d = json.loads((HERE / "alola_route01_layout.json").read_text(encoding="utf8"))
    from alola_iki_stage import plans as iki
    _, kanto = iki()
    candidate = json.loads((HERE / "alola_lab_candidate.json").read_text(encoding="utf8"))["maps"]
    rows = [r for r in candidate if r["id"] == ID or r["key"] == d["key"]]
    need(d["schema"] == 1 and d["id"] == ID and len(rows) == 1 and
         rows[0]["id"] == ID and rows[0]["key"] == d["key"] and
         rows[0]["source_code"] == "R01" and rows[0]["state"] == "reference_only",
         "Route 1 reservation differs")
    need(d["closed_ports"] == {"north":"alola:usum:iki_town", "east":"hauoli_outskirts_not_linked"}
         and d["enabled_events"] == 0, "this scope does not enable events or transfers")
    return d,kanto


def terrain(d):
    w,h = d["size"]
    need((w,h) == (34,29), "unexpected map dimensions")
    ground, over = [G]*(w*h), [0]*(w*h)
    blocked,path = set(),set()
    def index(x,y):
        need(0 <= x < w and 0 <= y < h, "feature outside map")
        return y*w + x
    def wall(x,y,t):
        i = index(x,y)
        need(over[i] == 0 and (x,y) not in path, "wall overlaps corridor or another obstacle")
        over[i] = t
        blocked.add((x,y))
    for x1,y1,x2,y2 in d["paths"]:
        need(x1 == x2 or y1 == y2, "RPG XP corridor should be orthogonal")
        for y in range(min(y1,y2)-1,max(y1,y2)+2):
            for x in range(min(x1,x2)-1,max(x1,x2)+2):
                if 0 < x < w-1 and 0 < y < h-1:
                    ground[index(x,y)] = D
                    path.add((x,y))
    for x1,y1,x2,y2 in d["grass_rectangles"]:
        for y in range(y1,y2+1):
            for x in range(x1,x2+1):
                need((x,y) not in path and ground[index(x,y)] == G, "grass overlaps main tread")
                ground[index(x,y)] = TALL
    x0,y0 = d["stairs"]
    for i,row in enumerate(STAIRS):
        for j,t in enumerate(row):
            p = x0+j,y0+i
            need(p in path, "stair is off the approach")
            ground[index(*p)] = t
    for y in range(h):
        for x in range(w):
            if x in (0,w-1) or y in (0,h-1):
                wall(x,y,TREE)
            elif y in (3,4) and x not in (6,7,8):
                wall(x,y,CLIFF)
    x1,y1,x2,y2 = d["bay"]
    for y in range(y1,y2+1):
        wall(x1-1,y,CLIFF)
        for x in range(x1,x2+1):
            wall(x,y,WATER)
    return (ground,over,[0]*(w*h)),blocked,path


def verify(d,layers,blocked,path):
    w,h = d["size"]
    anchors = {k:tuple(v) for k,v in d["anchors"].items()}
    need(set(anchors) == {"iki_stairs","hau_battle_approach","north_hill_grass",
         "starter_grass","home_outskirts_approach","bay_overlook"}, "wrong landmarks")
    north = anchors["iki_stairs"]
    east = anchors["home_outskirts_approach"]
    need(north[1] == 1 and east[0] == w-2 and (north[0],0) in blocked and
         (w-1,east[1]) in blocked, "future map seams must remain sealed")
    expected_stairs = {6,7,8}
    for y in (3,4):
        need({x for x in range(w) if (x,y) not in blocked} == expected_stairs,
             "upper Iki ledge bypass")
    grass = [anchors[k] for k in ("north_hill_grass","starter_grass")]
    need(all(layers[0][y*w+x] == TALL and (x,y) not in blocked for x,y in grass),
         "grass anchor is not on tall grass")
    def reachable(start, allowed):
        q,seen = deque([start]),{start}
        while q:
            x,y = q.popleft()
            for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if p in allowed and p not in seen:
                    seen.add(p)
                    q.append(p)
        return seen
    playable = {(x,y) for y in range(1,h-1) for x in range(1,w-1)} - blocked
    need(set(anchors.values()) <= reachable(east,playable), "isolated main-route landmark")
    need(north in reachable(east,path) and not blocked & path, "main route not joined")
    return len(playable)


def audit_real_sheet(palette, art, layers, blocked, size):
    import hashlib
    need(hashlib.sha256(art).hexdigest() == PALETTE_HASHES["art"],"wrong verified Kanto Outside PNG")
    for tag,fingerprint in PALETTE_HASHES.items():
        if tag != "art":
            need(hashlib.sha256(palette.attrs[tag].data).hexdigest() == fingerprint, f"wrong Kanto table {tag}")
    def field(attr,tile):
        return struct.unpack_from("<H",palette.attrs[attr].data,20+2*tile)[0]
    need(field("@terrain_tags",TALL) == 2 and field("@terrain_tags",WATER) == 7,
         "grass/sea terrain semantics differ")
    w,h = size
    need(all(t == WATER or 384 <= t < 384+8*502 for layer in layers for t in layer if t), "tile outside verified Outside")
    for i,(under,above,high) in enumerate(zip(*layers,strict=True)):
        hit = above or under
        need(not high and field("@priorities",hit) == 0, f"priority derivative at cell {i}")
        expected = 15 if (i%w,i//w) in blocked else 0
        need(field("@passages",hit)&15 == expected, f"Kanto collision differs at cell {i}, tile {hit}")


def assemble(game,out,d,kanto,layers,blocked):
    from hashlib import sha256
    from stage import serialize
    import re
    import tempfile
    import shutil
    infos = loads(read(game,"Data/MapInfos.rxdata"))
    names = {p.name.casefold() for p in (game/"Data").iterdir()}
    filename = f"Map{ID}.rxdata"
    need(ID not in infos and filename.casefold() not in names and kanto in infos, "collision or missing Pallet owner")
    source = loads(read(game,f"Data/Map{kanto:03}.rxdata"))
    tilesets = loads(read(game,"Data/Tilesets.rxdata"))
    idx = source.attrs["@tileset_id"]
    need(type(idx) is int and 0 < idx < len(tilesets), "wrong Kanto palette index")
    sheet = tilesets[idx]
    name = sheet.attrs["@tileset_name"].decode("ascii")
    need(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside",name),"not Kanto Outside")
    sea = sheet.attrs["@autotile_names"][0].decode("ascii")
    need(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Sea",sea), "unexpected Sea autotile name")
    need(sha256(read(game,f"Graphics/Autotiles/{sea}.png")).hexdigest()
         == "abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0",
         "wrong verified Kanto Sea autotile")
    audit_real_sheet(sheet,read(game,f"Graphics/Tilesets/{name}.png"),layers,blocked,d["size"])
    w,h = d["size"]
    cells = [t for layer in layers for t in layer]
    table = RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    audio = RubyObject("RPG::AudioFile",{"@name":b"","@volume":100,"@pitch":100})
    region_map = RubyObject("RPG::Map",{"@tileset_id":idx,"@width":w,"@height":h,
        "@autoplay_bgm":False,"@bgm":audio,"@autoplay_bgs":False,"@bgs":audio,
        "@encounter_list":[],"@encounter_step":30,"@data":table,"@events":{}})
    index = dict(infos)
    index[ID] = RubyObject("RPG::MapInfo",{"@name":b"[Alola pilot] Route 1 Main Ascent","@parent_id":0,
        "@order":max(v.attrs["@order"] for v in infos.values())+1,
        "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    need(not out.is_symlink(),"overlay output is a symlink")
    out = out.resolve()
    need(not os.path.lexists(out) and not out.is_relative_to(game) and not game.is_relative_to(out),
         "use a new scratch output folder outside the game")
    rawmap,rawindex = serialize(region_map),serialize(index)
    tmp = Path(tempfile.mkdtemp(prefix=".alola-route01-",dir=out.parent))
    receipt = {"map_id":ID,"map_sha256":sha256(rawmap).hexdigest(),
               "index_sha256":sha256(rawindex).hexdigest(),"native_tested":False,
               "sealed_ports":2,"events":0,"scope":"main_ascent_only"}
    try:
        (tmp/"Data").mkdir()
        (tmp/"Data"/filename).write_bytes(rawmap)
        (tmp/"Data/MapInfos.rxdata").write_bytes(rawindex)
        (tmp/"route01-terrain-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
        need(not os.path.lexists(out),"overlay destination became occupied")
        tmp.rename(out)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return receipt


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--game",type=Path)
    a.add_argument("--output",type=Path)
    opts = a.parse_args()
    if (opts.game is None) != (opts.output is None):
        a.error("provide both --game and --output, or neither")
    doc,kanto = layout()
    layers,blocked,path = terrain(doc)
    floor = verify(doc,layers,blocked,path)
    if opts.game:
        print("MAPID_ALOLA_AP03_ROUTE01_STAGED",
              json.dumps(assemble(opts.game.resolve(strict=True),opts.output,doc,kanto,layers,blocked)))
    else:
        print(f"MAPID_ALOLA_AP03_ROUTE01_MAIN_ASCENT_PLAN_OK map={ID} floor_cells={floor} sealed_ports=2")


if __name__ == "__main__":
    main()
