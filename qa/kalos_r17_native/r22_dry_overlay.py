"""Produce a detached native R22 fixture, only for the known no-Waterfall donor."""
from collections import deque
import json
from pathlib import Path
import struct
import sys

from build_johto_events import EVENT_CLASSES, event_page, ruby
from dry_overlay import BASE_INDEX, ROLE5_PASSAGE, ROLE5_PNG, digest, need, read
import kalos_final_routes as final
from kalos_opening_terrain import Terrain
from server.ruby_marshal import RubyData, loads, text
from stage import serialize

PORTICO = "PORTICO_R21_R22"
# Proven absent in the original pinned base. The R17 and Dendemille copies
# use the same numbers independently, and are never inputs to this fixture.
IDS = {PORTICO: 297, "R22": 298}
BANK = (22, 16)
STAIRS = ((1, 14), (14, 14), (14, 17), (22, 17), BANK)


def path_reachable(start, cells):
    covered = {start}
    next_up = deque([start])
    while next_up:
        x, y = next_up.popleft()
        for q in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            if q in cells and q not in covered:
                covered.add(q)
                next_up.append(q)
    return covered


def fixture(tileset, art_sha, known, all_sheets, base):
    recipient = all_sheets[tileset].attrs
    passage, tags = recipient["@passages"].data, recipient["@terrain_tags"]
    sheet = (tileset, passage, (len(passage)-20)//2, known, art_sha, tags)
    route = final.layouts({"SNOWBELLE": Terrain(25, 25).layout()})
    gained, new_sheet, fall = final.waterfall_layout(route["R22"], sheet, all_sheets, base, read)
    need(gained is route["R22"] and new_sheet is sheet and
         fall == {"status": "SEALED_NO_NATIVE_WATERFALL_TAGS"},
         "Unexpected native Waterfall evidence, refusing dry fallback fixture")
    masks = lambda tile: final.table_at(passage, tile) & 15
    result = {}
    for area, mid in IDS.items():
        spec = route[area]
        peer = next(k for k in IDS if k != area)
        port, other = spec["links"][peer], route[peer]["links"][area]
        trigger, standing, arrival = tuple(port["trigger"]), tuple(port["standing"]), tuple(other["standing"])
        matrix = spec["local_tile_slots"]
        w, h = len(matrix[0]), len(matrix)
        words = [0] * (w*h*3)
        ground = set()
        for y, row in enumerate(matrix):
            need(len(row) == w, "Jagged authored tiles")
            for x, pair in enumerate(row):
                t, up = pair
                need(t in known and up == 0 and masks(t) in (0, 15), "Unobserved/directional fixture tile")
                if masks(t) == 0:
                    ground.add((x, y))
                words[y*w+x] = t
        if area == PORTICO:
            need((standing, trigger, arrival) == ((21, 9), (22, 9), (1, 14)), "Porch port drift")
            # Do not mount the R21 edge or later cave: seal the unused gate tile.
            x, y = spec["links"]["R21"]["trigger"]
            need((x, y) == (11, 16) and (11, 3) not in ground and masks(808) == 15, "Other porch exits should stay closed")
            words[y*w+x] = 808
            ground.remove((x, y))
        else:
            need((standing, trigger, arrival) == ((1, 14), (0, 14), (21, 9)), "R22 port drift")
            closed = final.POOLS | final.BODY | {final.CREST}
            need(not closed.intersection(ground) and (22, 15) in final.POOLS and BANK in ground,
                 "Cascade boundary no longer solid")
            for x, y in closed:
                need(final.table_at(tags.data, words[y*w+x]) not in (8, 9), "Native tags at sealed cascade")
            walk = ground - {p for _, p, _, _ in final.ACTIONS["R22"]}
            need(BANK in path_reachable(standing, walk) and
                 final.UPPER_EXIT not in path_reachable(standing, walk), "Wrong reachable R22 bank/high ground")
            for (x, y), (dx, dy) in zip(STAIRS, STAIRS[1:]):
                need(x == dx or y == dy, "Bank path must use orthogonal runs")
                need(all((a,b) in walk for a in range(min(x,dx),max(x,dx)+1)
                                        for b in range(min(y,dy),max(y,dy)+1)), "Dry bank walk obstructed")
        need({trigger, standing} <= ground, "Port must stand on dry path")
        page = event_page(warp=(IDS[peer], *arrival), touch=True)
        if (area, peer) in final.INBOUND_GATES:
            final.gate(page)
        e = ruby("RPG::Event", id=port.get("event", 1), name=b"Detached R22 dry gate", x=trigger[0],
                 y=trigger[1], pages=[page])
        au = lambda: ruby("RPG::AudioFile", name=b"", volume=100, pitch=100)
        m = ruby("RPG::Map", width=w, height=h, tileset_id=tileset,
                 data=RubyData("Table", struct.pack("<5I", 3, w, h, 3, len(words)) +
                               struct.pack(f"<{len(words)}H", *words)),
                 events={port.get("event", 1): e}, encounter_list=[], encounter_step=30,
                 autoplay_bgm=False, autoplay_bgs=False, bgm=au(), bgs=au())
        final.bind(m, area, ground, [port], "", mid, fall)
        ids = {2, 4901} if area == PORTICO else {1, 4902}
        need(set(m.attrs["@events"]) == ids, "Unexpected event, e.g. waterfall beacon/return or cave transfer")
        result[f"Map{mid:03d}.rxdata"] = serialize(m, EVENT_CLASSES)
    return result


def stage(base, target):
    base = base.resolve(strict=True)
    target = target.absolute()
    need(base.name == "BlueFontes" and target.name == "kalos-r22-dry-overlay" and
         target.parent == base.parent and not target.exists(),
         "Use a fresh detached R22 sibling folder")
    index = read(base, "Data/MapInfos.rxdata")
    need(digest(index) == BASE_INDEX, "Different base registry")
    infos = loads(index)
    temp_ids = set(IDS.values())
    names = {p.name.casefold() for p in (base/"Data").iterdir()}
    need(not infos.keys() & temp_ids and not names & {f"map{i}.rxdata" for i in temp_ids},
         "R22 fixture positions not free; no substitute ID")
    receipt = json.loads(read(base, "Data/blue-kanto-install.json"))
    mid = receipt["maps"]["5"]
    need(type(mid) is int and mid in infos, "Missing actual Role 5 map")
    donor = loads(read(base, f"Data/Map{mid:03d}.rxdata")).attrs
    known = {k for (k,) in struct.iter_unpack("<H", donor["@data"].data[20:])}
    sheets = loads(read(base, "Data/Tilesets.rxdata"))
    tileset = donor["@tileset_id"]
    a = sheets[tileset].attrs
    graphic = text(a["@tileset_name"])
    need(graphic in ("Outside", "FRLG_Preview_Outside", "FRLG_Pilot_Outside") and
         digest(read(base, f"Graphics/Tilesets/{graphic}.png")) == ROLE5_PNG and
         digest(a["@passages"].data) == ROLE5_PASSAGE, "Role 5 official inputs changed")
    output = fixture(tileset, ROLE5_PNG, known, sheets, base)
    original = infos.copy()
    order = max(v.attrs["@order"] for v in infos.values())
    for label, mid in IDS.items():
        order += 1
        infos[mid] = ruby("RPG::MapInfo", name=f"QA {label} dry".encode("ascii"), parent_id=0,
                          order=order, expanded=False, scroll_x=0, scroll_y=0)
    new_index = serialize(infos)
    check = loads(new_index)
    need(set(check) - set(original) == temp_ids and all(check[k] == v for k, v in original.items()),
         "Foreign native registry changed")
    output["MapInfos.rxdata"] = new_index
    output["KalosFinalRoutes.rb"] = read(Path(__file__).resolve().parent, "KalosFinalRoutes.rb")
    target.mkdir()
    for k,v in output.items():
        (target/k).write_bytes(v)
    need(read(base, "Data/MapInfos.rxdata") == index, "Pinned base changed")
    print("KALOS_R22_DRY_OVERLAY_ONLY:2 maps; SEALED_NO_NATIVE_WATERFALL_TAGS")


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
