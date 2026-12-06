"""Author Iki Town exterior using only an existing Kanto Outside palette.

Without --game, check the hand-authored plan against the committed reservation.
With --game, verify actual Kanto tile IDs/passages and stage a separate overlay.
Never write to the input game, touch saves, or enable either future exit.
"""
from collections import deque
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))

from server.ruby_marshal import RubyData, RubyObject, loads

GRASS, DIRT, DIRT_LEFT, DIRT_RIGHT = 385, 490, 489, 491
TREE, CLIFF_CAP, CLIFF_FACE = 859, 1171, 1185
STAIRS = ((717, 718, 719), (725, 726, 727))
PLANK = (712, 713, 714)
PALETTE_HASHES = {
    "art": "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650",
    "@passages": "fba350b07b115503e7a5854d01a91e465d8a64bea88e2a5a8863ca63db1da12c",
    "@priorities": "573b6c86b6e50f949799793fe35ce164d375be4758b53b42e508fa3e15c5f693",
    "@terrain_tags": "a4bccaa361437546042ada2f95e4ada614c50c60f024f558b5155dd3ba1727e9",
}
# FRLG Outside facade pieces already used by the authored Kalos pilot.
HOUSE = (
    (1960, 1961, 1962, 1963, 1964),
    (1968, 1969, 1970, 1971, 1972),
    (1984, 1985, 1986, 1987, 1988),
    (1992, 1994, 1994, 1995, 1996),
)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(root, rel):
    p = root / rel
    need(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root), f"Missing or out-of-tree file: {rel}")
    return p.read_bytes()


def plans():
    doc = json.loads((HERE / "alola_iki_layout.json").read_text(encoding="utf8"))
    candidates = json.loads((HERE / "alola_lab_candidate.json").read_text(encoding="utf8"))
    by_key = {r["key"]: r for r in candidates["maps"]}
    own = [r for r in candidates["maps"] if r["id"] == 6000]
    need(len(own) == 1 and own[0] == by_key.get(doc["key"]), "MapID 6000 reservation mismatch")
    need(doc["schema"] == 1 and doc["id"] == 6000 and own[0]["source_code"] == "C01"
         and own[0]["state"] == "reference_only" and own[0]["name"] == doc["name"],
         "Iki is an isolated staging candidate, not already promoted")
    need(doc["future_ports"] == {"north": "alola:usum:mahalo_trail", "south": "alola:usum:route_01"}
         and all(by_key[k]["state"] == "reference_only" for k in doc["future_ports"].values()),
         "Only the two unopened source neighbors may be represented")
    kanto = json.loads((HERE / "kanto_remap_candidate.json").read_text(encoding="utf8"))
    role = kanto["maps"][doc["canonical_kanto_role"]]
    need(role["source_id"] == 5 and role["candidate_id"] == 276, "Kanto role 5 no longer maps to 276")
    return doc, role["candidate_id"]


def cells(doc):
    w, h = doc["size"]
    need((w, h) == (29, 27), "Unexpected authoring dimensions")
    plane = w * h
    ground, decoration = [GRASS] * plane, [0] * plane
    blocked = set()

    def obstacle(x, y, tile):
        need(0 <= x < w and 0 <= y < h and decoration[y*w+x] == 0, "Overlapping exterior objects")
        decoration[y*w+x] = tile
        if tile not in HOUSE[0]:  # roof overhang has priority 1 and allows walking behind it
            blocked.add((x, y))

    def path(row_intervals):
        for row, interval in row_intervals.items():
            x0, x1 = interval
            y = int(row)
            need(0 < x0 < x1 < w-1 and 0 < y < h-1, "Path crosses the closed exterior border")
            ground[y*w+x0:y*w+x1+1] = [DIRT_LEFT] + [DIRT]*(x1-x0-1) + [DIRT_RIGHT]

    path(doc["plaza_rows"])
    # The upper gathering space contains the octagonal wooden footprint.
    for row, (left, right) in doc["platform_rows"].items():
        y = int(row)
        for x in range(left, right+1):
            ground[y*w+x] = PLANK[0 if x == left else 2 if x == right else 1]
    for i, row in enumerate(STAIRS):
        y = doc["terrace_y"] + i
        for x, tile in enumerate(row, 13):
            ground[y*w+x] = tile
    for y in range(h):
        for x in range(w):
            if x in (0, w-1) or y in (0, h-1):
                obstacle(x, y, TREE)
            elif y in (doc["terrace_y"], doc["terrace_y"]+1) and x not in (13,14,15):
                # Two rows also leave no landing tile beyond a single ledge jump.
                obstacle(x,y,CLIFF_CAP if y == doc["terrace_y"] else CLIFF_FACE)
    for x,y in doc["greenery"]:
        need(ground[y*w+x] == GRASS, "A background tree blocks the authored path")
        obstacle(x,y,TREE)
    for facade in doc["facades"]:
        x0,y0 = facade["origin"]
        for dy,row in enumerate(HOUSE):
            for dx,tile in enumerate(row):
                obstacle(x0+dx,y0+dy,tile)
    return (ground, decoration, [0] * plane), blocked


def verify_walk(doc, walkable):
    w,h = doc["size"]
    north,south,steps,stage = (tuple(doc[k]) for k in (
        "north", "south", "central_stair_approach", "ceremonial_platform"))
    need({north,south,steps,stage} <= walkable, "Landmark cannot be walked to")
    need(all(0 < x < w-1 and 0 < y < h-1 for x,y in walkable), "Unowned exterior exit")
    need(all({x for x,y in walkable if y == row} == {13,14,15}
             for row in (doc["terrace_y"],doc["terrace_y"]+1)), "Unintended terrace shortcut")
    need(north[1] < stage[1] < steps[1] < south[1], "Wrong USUM landmark order")
    def reach(start,movement):
        todo = deque([start])
        seen = {start}
        while todo:
            x,y = todo.popleft()
            for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if p in movement and p not in seen:
                    seen.add(p)
                    todo.append(p)
        return seen
    need(walkable == reach(south,walkable), "Some outdoor cells or an approach are disconnected")
    no_pass = {p for p in walkable if p[1] != doc["terrace_y"]}
    need(north not in reach(south,no_pass), "The central terrace can be bypassed")


def audit_slots(sheet, art, layers, blocked, doc):
    """Conservative full-mask check: unexpected one-way tiles fail closed."""
    need(art[:8] == b"\x89PNG\r\n\x1a\n" and art[12:16] == b"IHDR", "Bad Kanto sheet")
    wp,hp = struct.unpack_from(">II",art,16)
    need(wp == 256 and hp > 0 and hp % 32 == 0, "Unexpected Kanto sheet dimensions")
    need(hashlib.sha256(art).hexdigest() == PALETTE_HASHES["art"], "Outside graphic mismatch")
    for name, expected in PALETTE_HASHES.items():
        if name != "art":
            need(hashlib.sha256(sheet.attrs[name].data).hexdigest() == expected, f"Kanto palette table differs: {name}")
    actual, masks, priorities = set(), sheet.attrs["@passages"].data, sheet.attrs["@priorities"].data
    w,h = doc["size"]
    for i,stack in enumerate(zip(*layers,strict=True)):
        used = tuple(t for t in stack if t)
        p = i % w, i // w
        need(all(384 <= t < 384 + 8*(hp//32) for t in used),
             f"Cell {p} contains a tile not evidenced by Kanto role 5")
        need(all(20+2*(t+1) <= min(len(masks),len(priorities)) for t in used),
             "Tile outside passages/priorities tables")
        flags = [struct.unpack_from("<H",masks,20+2*t)[0] & 15 for t in used]
        need(flags and set(flags) <= {0,15}, f"Unexpected directional collision at {p}")
        # Essentials inspects the top nonzero tile first. A completely
        # passable priority-zero overlay could mask a blocker below it.
        walk = True
        for t,mask in reversed(tuple(zip(used,flags,strict=True))):
            if mask == 15:
                walk = False
                break
            if struct.unpack_from("<H",priorities,20+2*t)[0] == 0:
                break
        if walk:
            actual.add(p)
        need(walk == (p not in blocked),f"Kanto passage differs from the authored terrain at {p}")
    verify_walk(doc,actual)


def build(game, output, doc, donor_id):
    from stage import serialize
    data = game / "Data"
    infos = loads(read(game, "Data/MapInfos.rxdata"))
    mapname = "Map6000.rxdata"
    need(doc["id"] not in infos and not any(p.name.casefold() == mapname.casefold() for p in data.iterdir()),
         "MapID 6000 already exists in disk or index; no changes")
    need(donor_id in infos, "Reindexed Kanto role 5 not installed in this scratch build")
    donor = loads(read(game, f"Data/Map{donor_id:03}.rxdata"))
    palette = loads(read(game,"Data/Tilesets.rxdata"))
    tile = donor.attrs["@tileset_id"]
    need(type(tile) is int and 0 < tile < len(palette), "Invalid Kanto palette")
    sheet = palette[tile]
    name = sheet.attrs["@tileset_name"].decode("ascii")
    need(re.fullmatch(r"(?:[A-Za-z0-9]+_)*Outside",name), f"Not a known Outside-type palette: {name}")
    art = read(game, f"Graphics/Tilesets/{name}.png")
    layers, blocked = cells(doc)
    audit_slots(sheet,art,layers,blocked,doc)
    w,h = doc["size"]
    flat = tuple(v for layer in layers for v in layer)
    table = RubyData("Table",struct.pack("<5I",3,w,h,3,len(flat))+struct.pack(f"<{len(flat)}H",*flat))
    blank_audio = RubyObject("RPG::AudioFile",{"@name":b"","@volume":100,"@pitch":100})
    authored = RubyObject("RPG::Map",{
        "@tileset_id":tile, "@width":w, "@height":h,
        "@autoplay_bgm":False, "@bgm":blank_audio, "@autoplay_bgs":False, "@bgs":blank_audio,
        "@encounter_list":[], "@encounter_step":30, "@data":table, "@events":{},
    })
    record = RubyObject("RPG::MapInfo", {
        "@name":b"[Alola pilot] Iki Town","@parent_id":0,
        "@order":max(row.attrs["@order"] for row in infos.values())+1,
        "@expanded":False,"@scroll_x":0,"@scroll_y":0,
    })
    index = dict(infos)
    index[6000] = record
    need(not output.is_symlink(), "Output must not be a symlink")
    output = output.resolve()
    need(not output.exists() and not output.is_relative_to(game) and not game.is_relative_to(output),
         "Choose a new scratch output folder outside the input game")
    exported, indexing = serialize(authored), serialize(index)
    receipt = {
        "id":6000,"kind":"authored_overlay_only","kanto_palette_slot":tile,"kanto_palette":name,
        "unchanged_existing_indexes":len(infos),"inbound_ports_enabled":0,"outbound_ports_enabled":0,
        "map_sha256":hashlib.sha256(exported).hexdigest(),"index_sha256":hashlib.sha256(indexing).hexdigest(),
        "kanto_sheet_sha256":hashlib.sha256(art).hexdigest(),"native_playtest":False,
    }
    tmp = Path(tempfile.mkdtemp(prefix=".alola-iki-",dir=output.parent))
    try:
        (tmp / "Data").mkdir()
        (tmp / "Data" / mapname).write_bytes(exported)
        (tmp / "Data/MapInfos.rxdata").write_bytes(indexing)
        (tmp / "iki-terrain-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
        need(not output.exists(), "Output path appeared while staging")
        tmp.rename(output)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return receipt


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game",type=Path,help="A prepared disposable MapID Windows game tree (read only)")
    ap.add_argument("--output",type=Path,help="Nonexistent overlay directory outside the game")
    args = ap.parse_args()
    doc,donor_id = plans()
    layers,blocked = cells(doc)
    w,h = doc["size"]
    verify_walk(doc,{(x,y) for x in range(w) for y in range(h)} - blocked)
    if (args.game is None) != (args.output is None):
        ap.error("Provide both --game and --output or neither")
    if args.game:
        print("MAPID_ALOLA_IKI_OVERLAY_STAGED",json.dumps(build(args.game.resolve(strict=True),args.output,doc,donor_id)))
    else:
        print("MAPID_ALOLA_IKI_ORIGINAL_PLAN_OK size=29x27, index=6000 candidate, usable_cells=" + str(len(layers[0])-len(blocked)))


if __name__ == "__main__":
    main()
