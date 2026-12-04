"""AP04: original Mahalo approach geometry, independent of AP03 native gates."""
import argparse
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import struct
import tempfile

from alola_iki_stage import HERE, PALETTE_HASHES, STAIRS, need, plans as iki_plans, read
from server.ruby_marshal import RubyData, RubyObject, loads

ID = 6028
GRASS, PATH, BUSH, RIDGE_TOP, RIDGE_FRONT = 385, 490, 859, 1171, 1185


def load_plan():
    d = json.loads((HERE / "alola_mahalo_layout.json").read_text(encoding="utf8"))
    references = json.loads((HERE / "alola_lab_candidate.json").read_text(encoding="utf8"))["maps"]
    match = [r for r in references if r["id"] == ID or r["key"] == d["key"]]
    need(len(match) == 1 and match[0]["id"] == ID == d["id"] and d["schema"] == 1
         and match[0]["state"] == "reference_only" and match[0]["key"] == d["key"],
         "Mahalo candidate id or ownership changed")
    expected = {"south":{"key":"alola:usum:iki_town","enabled":False},
                "north":{"key":"pending:alola_plank_bridge","enabled":False}}
    need(d["ports"] == expected and d["events"] is False, "pilot must not mount Plank Bridge, events or transfers")
    _, kanto = iki_plans()
    return d,kanto


def draw(d):
    w,h = d["size"]
    need((w,h) == (26,31),"unexpected Mahalo terrain dimensions")
    base, objects = [GRASS]*(w*h),[0]*(w*h)
    tread,blocked = set(),set()
    def ix(x,y):
        need(0 <= x < w and 0 <= y < h,"feature out of map")
        return x+y*w
    def wall(x,y,t):
        j = ix(x,y)
        need(not objects[j] and (x,y) not in tread,"wall overlaps another object or the tread")
        objects[j] = t
        blocked.add((x,y))
    for x1,y1,x2,y2 in d["segments"]:
        need((x1 == x2) != (y1 == y2),"route shape must be a nonempty axial segment")
        for x in range(min(x1,x2)-1,max(x1,x2)+2):
            for y in range(min(y1,y2)-1,max(y1,y2)+2):
                if 0 < x < w-1 and 0 < y < h-1:
                    base[ix(x,y)] = PATH
                    tread.add((x,y))
    for y in range(h):
        for x in range(w):
            if x in (0,w-1) or y in (0,h-1):
                wall(x,y,BUSH)
    for t in d["terraces"]:
        center,top = t["x"],t["upper"]
        for dy,row in enumerate(STAIRS):
            y = top+dy
            for x in range(1,w-1):
                if center-1 <= x <= center+1:
                    need((x,y) in tread,"stair disconnected from tread")
                    base[ix(x,y)] = row[x-center+1]
                else:
                    wall(x,y,RIDGE_TOP if dy == 0 else RIDGE_FRONT)
    x0,y0,x1,y1 = d["east_ravine"]
    for y in range(y0,y1+1):
        for x in range(x0,x1+1):
            if (x,y) not in blocked:
                wall(x,y,RIDGE_FRONT)
    for x,y in d["bushes"]:
        wall(x,y,BUSH)
    return (base,objects,[0]*(w*h)),blocked,tread


def connected(start, allowed):
    found,q = {start},deque([start])
    while q:
        x,y = q.popleft()
        for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if p in allowed and p not in found:
                found.add(p)
                q.append(p)
    return found


def verify(d,layers,blocked,tread):
    w,h=d["size"]
    p = {k:tuple(v) for k,v in d["anchors"].items()}
    need(set(p)=={"iki_approach","first_switchback","lillie_approach","second_switchback",
         "plank_bridge_approach"},"canonical approach anchor set changed")
    south,north = p["iki_approach"],p["plank_bridge_approach"]
    need(south[1] == h-2 and north[1] == 1 and (south[0],h-1) in blocked
         and (north[0],0) in blocked,"both unopened destinations must remain sealed")
    floor={(x,y) for y in range(h) for x in range(w)} - blocked
    need(set(p.values()) <= connected(south,tread) and connected(south,tread) <= floor,
         "isolated tread or landmark")
    need(south in connected(north,tread),"return to Iki approach missing")
    for t in d["terraces"]:
        x,y = t["x"],t["upper"]
        need(all({i for i in range(w) if (i,y+dy) in floor} == {x-1,x,x+1} for dy in (0,1)),
             "ledge bypass")
        need(all(tuple(layers[0][(y+dy)*w+x-1:(y+dy)*w+x+2]) == row
                 for dy,row in enumerate(STAIRS)),"unexpected stair shape")
    return len(tread)


def export_overlay(game, out, d, donor_id, layers, blocked):
    from stage import serialize
    index = loads(read(game,"Data/MapInfos.rxdata"))
    name = f"Map{ID}.rxdata"
    need(ID not in index and not any(p.name.casefold() == name.casefold() for p in (game/"Data").iterdir())
         and donor_id in index, "Mahalo ID already occupied or Kanto Palette owner absent")
    map_donor = loads(read(game,f"Data/Map{donor_id:03}.rxdata"))
    catalog = loads(read(game,"Data/Tilesets.rxdata"))
    idx = map_donor.attrs["@tileset_id"]
    need(type(idx) is int and 0 < idx < len(catalog),"Kanto tileset index changed")
    palette = catalog[idx].attrs
    sheet = palette["@tileset_name"].decode("ascii")
    need(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside",sheet),"Kanto Outside is required")
    art = read(game,f"Graphics/Tilesets/{sheet}.png")
    need(sha256(art).hexdigest() == PALETTE_HASHES["art"],"Kanto graphic provenance mismatch")
    for key,expected in PALETTE_HASHES.items():
        if key != "art":
            need(sha256(palette[key].data).hexdigest() == expected, f"Palette provenance mismatch: {key}")
    w,h = d["size"]
    for i,(ground,upper,high) in enumerate(zip(*layers,strict=True)):
        top = upper or ground
        need(not high and 384 <= top < (384+8*502)
             and struct.unpack_from("<H",palette["@priorities"].data,20+2*top)[0] == 0,
             "unsupported stage tile")
        mode = struct.unpack_from("<H",palette["@passages"].data,20+2*top)[0]&15
        need(mode == (15 if (i%w,i//w) in blocked else 0),"actual Kanto collision differs")
    flat = [t for layer in layers for t in layer]
    mat = RubyData("Table",struct.pack("<5I",3,w,h,3,len(flat))+struct.pack(f"<{len(flat)}H",*flat))
    audio = RubyObject("RPG::AudioFile",{"@name":b"","@volume":100,"@pitch":100})
    obj = RubyObject("RPG::Map",{"@tileset_id":idx,"@width":w,"@height":h,
        "@autoplay_bgm":False,"@bgm":audio,"@autoplay_bgs":False,"@bgs":audio,
        "@encounter_list":[],"@encounter_step":30,"@data":mat,"@events":{}})
    proposed = dict(index)
    proposed[ID] = RubyObject("RPG::MapInfo",{"@name":b"[Alola pilot] Mahalo Trail","@parent_id":0,
        "@order":max(x.attrs["@order"] for x in index.values())+1,
        "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    need(not out.is_symlink(),"symlink output not allowed")
    out=out.resolve()
    need(not out.exists() and not out.is_relative_to(game) and not game.is_relative_to(out),
         "only a new scratch output outside the game is allowed")
    rm,ri=serialize(obj),serialize(proposed)
    meta={"id":ID,"map_sha256":sha256(rm).hexdigest(),"index_sha256":sha256(ri).hexdigest(),
          "scope":"approach_only","enabled_ports":0,"enabled_events":0,"native_tested":False}
    tmp=Path(tempfile.mkdtemp(prefix=".alola-mahalo-",dir=out.parent))
    try:
        (tmp/"Data").mkdir()
        (tmp/"Data"/name).write_bytes(rm)
        (tmp/"Data/MapInfos.rxdata").write_bytes(ri)
        (tmp/"mahalo-receipt.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf8")
        need(not out.exists(),"scratch output became occupied")
        tmp.rename(out)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return meta


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--game",type=Path)
    a.add_argument("--output",type=Path)
    args=a.parse_args()
    if (args.game is None) != (args.output is None):
        a.error("provide both --game and --output or neither")
    d,id_ = load_plan()
    layers,blocked,tread = draw(d)
    usable = verify(d,layers,blocked,tread)
    if args.game:
        print("MAPID_ALOLA_AP04_MAHALO_STAGED",
              json.dumps(export_overlay(args.game.resolve(strict=True),args.output,d,id_,layers,blocked)))
    else:
        print(f"MAPID_ALOLA_AP04_MAHALO_TRAIL_APPROACH_PLAN_OK map={ID} tread_cells={usable} sealed_ports=2")


if __name__ == "__main__":
    main()
