"""Route 17 Posto/trilha seca fixture for the pinned disposable Windows base."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from build_johto_events import EVENT_CLASSES, event_page, ruby
from kalos_opening_terrain import Terrain
from kalos_route17_trail import layouts
from server.ruby_marshal import RubyData, loads, text
from stage import serialize

BASE_INDEX = "9dd4a326917cf34fce772722a0b9a17cf93d4b3c31296e172f70958551d50845"
ROLE5_PNG = "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
ROLE5_PASSAGE = "fba350b07b115503e7a5854d01a91e465d8a64bea88e2a5a8863ca63db1da12c"
# Existing #446 fixture numbers; only a fresh ephemeral base with exact hash
# may use them. Not to be entered in the MAPID registry, ever.
IDS = {"R17_PORTAO": 297, "R17_TRILHA_BAIXA": 298}


def need(value, message):
    if not value:
        raise ValueError(message)


def digest(blob):
    return sha256(blob).hexdigest()


def read(root, rel):
    p = root / rel
    need(p.resolve(strict=True) == p and not p.is_symlink() and p.is_file(), "Unsafe fixture input")
    return p.read_bytes()


def make_geometry():
    # Dendemille is an input only because authored layouts paint its entry;
    # it does not enter the overlay or receive a fixture ID.
    return layouts({"DENDEMILLE": Terrain(35, 25).layout()})


def make_maps(tileset_id, passage, known):
    geometry = make_geometry()
    blobs, rows = {}, []
    for label, area in geometry.items():
        kind = next(k for k in IDS if k != label)
        own, peer = area["links"][kind], geometry[kind]["links"][label]
        before, trigger, after = tuple(own["standing"]), tuple(own["trigger"]), tuple(peer["standing"])
        need(abs(before[0] - trigger[0]) + abs(before[1] - trigger[1]) == 1, "Not a touching gate")
        mask = lambda x, y: struct.unpack_from("<H", passage, 20 + 2 * area["local_tile_slots"][y][x][0])[0] & 15
        need(mask(*before) == mask(*trigger) == 0, "Port not dry")
        grid = area["local_tile_slots"]
        width, height = len(grid[0]), len(grid)
        words = [0] * (width * height * 3)
        for y, row in enumerate(grid):
            need(len(row) == width, "Native route grid malformed")
            for x, pair in enumerate(row):
                need(len(pair) == 2 and pair[1] == 0 and pair[0] in known and mask(x, y) in (0, 15),
                     "Unexpected authored dry tile for this donor")
                words[y * width + x] = pair[0]
        if label == "R17_TRILHA_BAIXA":
            need(mask(29, 17) == 0 and mask(30, 17) == 15, "Unverified snow edge must stay solid")
        draft = ruby("RPG::Map", width=width, height=height, tileset_id=tileset_id,
                     data=RubyData("Table", struct.pack("<5I", 3, width, height, 3, len(words)) +
                                   struct.pack(f"<{len(words)}H", *words)),
                     events={1: ruby("RPG::Event", id=1, name=b"R17 detached dry gate",
                                     x=trigger[0], y=trigger[1],
                                     pages=[event_page(warp=(IDS[kind], *after), touch=True)])},
                     encounter_list=[], encounter_step=30, autoplay_bgm=False, autoplay_bgs=False,
                     bgm=ruby("RPG::AudioFile", name=b"", volume=100, pitch=100),
                     bgs=ruby("RPG::AudioFile", name=b"", volume=80, pitch=100))
        blobs[f"Map{IDS[label]:03d}.rxdata"] = serialize(draft, EVENT_CLASSES)
        rows.append([IDS[label], 1, *before, IDS[kind], *after])
    return blobs, rows


def stage(base, output):
    base = base.resolve(strict=True)
    output = output.absolute()
    need(output.name == "kalos-r17-dry-overlay" and not output.exists() and
         not output.is_relative_to(base) and not base.is_relative_to(output),
         "Use a fresh, detached overlay folder")
    before = read(base, "Data/MapInfos.rxdata")
    need(digest(before) == BASE_INDEX, "Different base registry: do not pick substitute IDs")
    infos = loads(before)
    names = {f.name.casefold() for f in (base / "Data").iterdir()}
    need(not (infos.keys() & set(IDS.values())) and not names & {f"map{i}.rxdata" for i in IDS.values()},
         "Only use genuinely unoccupied fixture positions")
    receipt = json.loads(read(base, "Data/blue-kanto-install.json"))
    kanto_id = receipt["maps"]["5"]
    need(type(kanto_id) is int and kanto_id in infos, "Role 5 map missing from Kanto receipt/index")
    m = loads(read(base, f"Data/Map{kanto_id:03d}.rxdata")).attrs
    known = {i for (i,) in struct.iter_unpack("<H", m["@data"].data[20:])}
    sheets = loads(read(base, "Data/Tilesets.rxdata"))
    index = m["@tileset_id"]
    a = sheets[index].attrs
    graphic = text(a["@tileset_name"])
    need(graphic in ("Outside", "FRLG_Preview_Outside", "FRLG_Pilot_Outside"), "Wrong donor palette")
    need(digest(read(base, f"Graphics/Tilesets/{graphic}.png")) == ROLE5_PNG and
         digest(a["@passages"].data) == ROLE5_PASSAGE, "Outside art or native mask changed")
    blobs, rows = make_maps(index, a["@passages"].data, known)
    orig = infos.copy()
    order = max(info.attrs["@order"] for info in infos.values())
    for label, mid in IDS.items():
        order += 1
        infos[mid] = ruby("RPG::MapInfo", name=f"Kalos R17 QA - {label}".encode("ascii"),
                          parent_id=0, order=order, expanded=False, scroll_x=0, scroll_y=0)
    combined = serialize(infos)
    check = loads(combined)
    need(set(check) - set(orig) == set(IDS.values()) and all(check[k] == v for k, v in orig.items()),
         "Overlay changed foreign map metadata")
    output.mkdir()
    (output / "MapInfos.rxdata").write_bytes(combined)
    for name, blob in blobs.items():
        (output / name).write_bytes(blob)
    (output / "transfers.csv").write_text("".join(",".join(map(str, r)) + "\n" for r in rows), encoding="ascii")
    need(read(base, "Data/MapInfos.rxdata") == before, "Source index should not change")
    print("KALOS_R17_DRY_OVERLAY_ONLY:2 maps, 2 candidate links; no MapID allocation", flush=True)


if __name__ == "__main__":
    stage(Path(sys.argv[1]), Path(sys.argv[2]))
