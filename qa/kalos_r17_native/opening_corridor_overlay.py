"""Native early Kalos, anonymous isolated three-map overlay on a pinned base."""
from collections import deque
import json
from pathlib import Path
import struct
import sys

from build_johto_events import EVENT_CLASSES, event_page, ruby
from dry_overlay import BASE_INDEX, ROLE5_PASSAGE, ROLE5_PNG, digest, need, read
from kalos_opening_terrain import opening_extension
from server.ruby_marshal import RubyData, loads, text
from stage import serialize

IDS = {"VANIVILLE": 299, "R01": 297, "AQUACORDE": 298}  # QA only, not reserved.
EDGES = (("VANIVILLE", "R01"), ("R01", "AQUACORDE"))
DIRS = {(0, 1): 2, (-1, 0): 4, (1, 0): 6, (0, -1): 8}
DIMENSIONS = {"VANIVILLE": (19, 14), "R01": (19, 13), "AQUACORDE": (27, 21)}


def direction(a, b):
    return DIRS[(b[0]-a[0], b[1]-a[1])]


def path(start, end, allowed):
    need({start, end} <= allowed, "Walk starts or ends on a wall")
    queue, old = deque([start]), {start: None}
    while queue and end not in old:
        x, y = queue.popleft()
        for dx, dy in DIRS:
            p = (x+dx, y+dy)
            if p in allowed and p not in old:
                old[p] = (x, y)
                queue.append(p)
    need(end in old, "No walkable continuous path")
    steps = []
    q = end
    while old[q] is not None:
        steps.append((old[q], direction(old[q], q)))
        q = old[q]
    return steps[::-1]


def build(original, tile_id, known, passage):
    need(set(original) == {"QUARTO", "TERREO", "VANIVILLE"}, "Original geometry receipt changed")
    layouts = {"VANIVILLE": original["VANIVILLE"]} | opening_extension()
    masks = lambda tile: struct.unpack_from("<H", passage, 20+2*tile)[0] & 15
    files, movement, transfers = {}, {}, {}
    for key, mid in IDS.items():
        m = layouts[key]
        tiles, links = m["local_tile_slots"], m["links"]
        width, height = DIMENSIONS[key]
        n = width*height
        need(len(tiles) == height and all(len(row)==width for row in tiles), "Authored map size mismatch")
        words = [0] * (3*n)
        walkable = set()
        for y, row in enumerate(tiles):
            for x, cell in enumerate(row):
                need(len(cell)==2 and cell[0] and set(cell) <= known and
                     all(masks(t) in (0,15) for t in cell), "Unobserved/directional Kanto tile")
                a, b = cell
                words[y*width+x], words[n+y*width+x] = a, b
                if masks(a)==0 and masks(b)==0:
                    walkable.add((x,y))
        events = {}
        for k, (peer, port) in enumerate(sorted(links.items()), 1):
            start, trigger = tuple(port["standing"]), tuple(port["trigger"])
            need({start,trigger} <= walkable, "Port not on dry ground")
            d = direction(start, trigger)
            if (key, peer) not in EDGES and (peer, key) not in EDGES:
                # Only suppress the threshold, not nearby tiles. The #446
                # house landing remains dry and the later R02 route is not mounted.
                x, y = trigger
                need(masks(808)==15 and peer in ("TERREO","R02"), "Unaccounted branch")
                words[y*width+x], words[n+y*width+x] = 808, 0
                walkable.remove(trigger)
                continue
            other = layouts[peer]["links"][key]
            landing = tuple(other["standing"])
            facing = direction(tuple(other["trigger"]), landing)
            page = event_page(warp=(IDS[peer], *landing),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4] = facing
            events[k] = ruby("RPG::Event", id=k, x=trigger[0], y=trigger[1], name=b"Kalos detached opening gate", pages=[page])
            transfers[key,peer] = (start, landing, k, d, facing)
            walkable.remove(trigger)
        movement[key] = walkable
        data = RubyData("Table",struct.pack("<5I",3,width,height,3,len(words))+
                        struct.pack(f"<{len(words)}H",*words))
        au=lambda: ruby("RPG::AudioFile",name=b"",volume=100,pitch=100)
        maprow=ruby("RPG::Map",width=width,height=height,tileset_id=tile_id,data=data,
                    events=events,encounter_step=30,encounter_list=[],autoplay_bgm=False,
                    autoplay_bgs=False,bgm=au(),bgs=au())
        files[f"Map{mid:03d}.rxdata"] = serialize(maprow,EVENT_CLASSES)
    home=tuple(layouts["VANIVILLE"]["links"]["TERREO"]["standing"])
    plaza=tuple(layouts["AQUACORDE"]["landmarks"]["plaza_center"])
    need(home==(5,6) and plaza==(13,10), "The original housing/plaza connection changed")
    at, current = home, "VANIVILLE"
    itinerary = []

    def walk(toward):
        for (x, y), d in path(at,toward,movement[current]):
            itinerary.append(("W",IDS[current],x,y,d))

    for peer in ("R01","AQUACORDE","R01","VANIVILLE"):
        start, dest, event, touch, face = transfers[current,peer]
        if current=="AQUACORDE":
            walk(plaza)
            at=plaza
        walk(start)
        itinerary.append(("T",IDS[current],*start,event,touch,IDS[peer],*dest,face))
        at, current = dest, peer
    walk(home)
    files["itinerary.csv"] = "".join(",".join(map(str,row))+"\n" for row in itinerary).encode("ascii")
    return files


def stage(base, output, authored):
    base = base.resolve(strict=True)
    output = output.absolute()
    need(base.name=="BlueFontes" and base.parent==output.parent and
         output.name=="kalos-opening-corridor-overlay" and not output.exists(), "Use a fresh isolated overlay")
    original=read(base,"Data/MapInfos.rxdata")
    need(digest(original)==BASE_INDEX,"Different published registry")
    infos=loads(original)
    used=set(IDS.values())
    need(not infos.keys() & used and not {p.name.casefold() for p in (base/"Data").iterdir()} &
         {f"map{i}.rxdata" for i in used}, "QA map overlaps a prior map; no substitution")
    k=json.loads(read(base,"Data/blue-kanto-install.json"))["maps"]["5"]
    need(type(k) is int and k in infos,"Role 5 missing from pinned base")
    donor=loads(read(base,f"Data/Map{k:03d}.rxdata")).attrs
    tile_id=donor["@tileset_id"]
    known={tile for (tile,) in struct.iter_unpack("<H",donor["@data"].data[20:])}
    attrs=loads(read(base,"Data/Tilesets.rxdata"))[tile_id].attrs
    graphic=text(attrs["@tileset_name"])
    passage=attrs["@passages"].data
    need(graphic in ("Outside","FRLG_Preview_Outside","FRLG_Pilot_Outside") and
         digest(read(base,f"Graphics/Tilesets/{graphic}.png"))==ROLE5_PNG and digest(passage)==ROLE5_PASSAGE,
         "Official role 5 donor changed")
    layout=json.loads(read(authored.resolve(strict=True).parent,authored.name))
    out=build(layout,tile_id,known,passage)
    prior=infos.copy()
    order=max(a.attrs["@order"] for a in infos.values())
    for n,(label,mid) in enumerate(IDS.items(),1):
        infos[mid]=ruby("RPG::MapInfo",name=f"Kalos {label} QA".encode("ascii"),parent_id=0,order=order+n,
                        expanded=False,scroll_x=0,scroll_y=0)
    index=serialize(infos)
    check=loads(index)
    need(set(check)-set(prior)==used and all(check[k]==a for k,a in prior.items()),
         "Foreign map metadata changed")
    out["MapInfos.rxdata"]=index
    output.mkdir()
    for name, blob in out.items():
        (output/name).write_bytes(blob)
    need(read(base,"Data/MapInfos.rxdata")==original,"Published index must be unchanged")
    print("KALOS_OPENING_CONTIGUOUS_DRY_OVERLAY_ONLY:3_MAPS_4_TRANSFERS")


if __name__ == "__main__":
    stage(*map(Path,sys.argv[1:]))
