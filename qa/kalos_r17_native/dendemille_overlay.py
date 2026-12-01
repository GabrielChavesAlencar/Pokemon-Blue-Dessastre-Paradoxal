"""Add the Dendemille QA boundary to a proven detached Route 17 overlay."""
import json
from pathlib import Path
import struct
import sys

from build_johto_events import EVENT_CLASSES, event_page, ruby
from dry_overlay import BASE_INDEX, IDS, ROLE5_PASSAGE, ROLE5_PNG, digest, need, read
from kalos_dendemille import layouts as town_layouts
from kalos_opening_terrain import Terrain
from kalos_route17_trail import gate, layouts as trail_layouts
from server.ruby_marshal import RubyData, loads, text
from stage import serialize

TOWN = 299  # Scratch only; fail if ever present in this pinned fixture.
POST = IDS["R17_PORTAO"]
TRAIL = IDS["R17_TRILHA_BAIXA"]


def extension(tileset, known, passage, posto, guard_source):
    layout = town_layouts({"R15": Terrain(37, 21).layout()})
    areas = trail_layouts(layout)
    town = layout["DENDEMILLE"]
    east = town["links"]["R17_PORTAO"]
    west = areas["R17_PORTAO"]["links"]["DENDEMILLE"]
    need((east["standing"], east["trigger"], west["standing"], west["trigger"]) ==
         ([33, 17], [34, 17], [1, 13], [0, 13]), "Dendemille ↔ Posto contract changed")
    ground = town["local_tile_slots"]
    width, height = 35, 25
    layers = [0] * (width * height * 3)
    mask = lambda tile: struct.unpack_from("<H", passage, 20 + 2 * tile)[0] & 15
    need(len(ground) == height and all(len(r) == width for r in ground), "Wrong town geometry")
    for y, row in enumerate(ground):
        for x, pair in enumerate(row):
            need(len(pair) == 2 and set(pair) <= known and all(mask(tile) in (0, 15) for tile in pair),
                 "Town includes an unobserved or directional donor tile")
            layers[y * width + x], layers[height * width + y * width + x] = pair
    for x, y in (east["standing"], east["trigger"]):
        need(ground[y][x][1] == 0 and mask(ground[y][x][0]) == 0, "Town gate is not dry")
    for port in ("R15", "CENTRO_POKEMON_DENDEMILLE", "CASA_GOLPES_DENDEMILLE"):
        x, y = town["links"][port]["trigger"]
        layers[y * width + x] = 808
        layers[height * width + y * width + x] = 0
    page = event_page(warp=(POST, *west["standing"]), touch=True)
    gate(page)  # Exact production command 111/201/411/355/412 including predicate.
    need(b"def self.open?" in guard_source and b"crisis_resolved?" in guard_source,
         "Route 17 script missing its guarded story chain")
    e = ruby("RPG::Event", id=east["event"], name=b"R17 detached guard",
             x=east["trigger"][0], y=east["trigger"][1], pages=[page])
    audio = lambda: ruby("RPG::AudioFile", name=b"", volume=100, pitch=100)
    native = ruby("RPG::Map", width=width, height=height, tileset_id=tileset,
                  data=RubyData("Table", struct.pack("<5I", 3, width, height, 3, len(layers)) +
                                struct.pack(f"<{len(layers)}H", *layers)),
                  events={east["event"]: e}, encounter_step=30, encounter_list=[],
                  autoplay_bgm=False, autoplay_bgs=False, bgm=audio(), bgs=audio())
    old = posto.attrs["@events"].copy()
    need(set(old) == {1}, "Previously proven Posto no longer matches")
    data = posto.attrs["@data"].data
    need(posto.attrs["@width"] == 25 and posto.attrs["@height"] == 19 and
         all(mask(struct.unpack_from("<H", data, 20 + 2 * (y * 25 + x))[0]) == 0
             for x, y in (west["standing"], west["trigger"])), "Existing Posto west edge is not dry")
    # The old QA event 1 is already the eastern transfer. Do not renumber,
    # replace, or alter it; detached QA only uses a separate synthetic event key.
    posto.attrs["@events"][2] = ruby("RPG::Event", id=2, name=b"Dendemille detached return",
                                     x=west["trigger"][0], y=west["trigger"][1],
                                     pages=[event_page(warp=(TOWN, *east["standing"]), touch=True)])
    a, b = (serialize(o, EVENT_CLASSES) for o in (native, posto))
    need(loads(b).attrs["@events"][1] == old[1], "Old east transfer changed in the extended Posto")
    return a, b


def stage(base, dry, out):
    base, dry = (p.resolve(strict=True) for p in (base, dry))
    out = out.absolute()
    need(dry.name == "kalos-r17-dry-overlay" and out.name == "kalos-r17-dendemille-overlay"
         and base.parent == dry.parent == out.parent and not out.exists(), "Expected fresh sibling QA folders")
    original = read(base, "Data/MapInfos.rxdata")
    need(digest(original) == BASE_INDEX, "Refusing another MapInfos input")
    infos = loads(original)
    ids = {POST, TRAIL, TOWN}
    need(not ids.intersection(infos) and
         not {f"map{k}.rxdata" for k in ids}.intersection(f.name.casefold() for f in (base/"Data").iterdir()),
         "Fixture slot already occupied; no replacement allocation")
    prior = loads(read(dry, "MapInfos.rxdata"))
    need(set(prior) - set(infos) == {POST, TRAIL} and all(prior[k] == v for k, v in infos.items()),
         "Earlier detached index no longer matches pinned base")
    kanto_id = json.loads(read(base, "Data/blue-kanto-install.json"))["maps"]["5"]
    donor = loads(read(base, f"Data/Map{kanto_id:03d}.rxdata")).attrs
    known = {i for (i,) in struct.iter_unpack("<H", donor["@data"].data[20:])}
    tileset = donor["@tileset_id"]
    ts = loads(read(base, "Data/Tilesets.rxdata"))[tileset].attrs
    graphic = text(ts["@tileset_name"])
    need(graphic in ("Outside", "FRLG_Preview_Outside", "FRLG_Pilot_Outside") and
         digest(read(base, f"Graphics/Tilesets/{graphic}.png")) == ROLE5_PNG and
         digest(ts["@passages"].data) == ROLE5_PASSAGE, "Role 5 donor changed")
    scripts = Path(__file__).resolve().parent
    dusk = {n: read(scripts, n) for n in ("KalosRoute17Trail.rb", "KalosFrostCavern.rb")}
    old_post, old_trail = (read(dry, f"Map{k:03d}.rxdata") for k in (POST, TRAIL))
    town, posto = extension(tileset, known, ts["@passages"].data, loads(old_post), dusk["KalosRoute17Trail.rb"])
    prior[TOWN] = ruby("RPG::MapInfo", name=b"Kalos QA - Dendemille east edge",
                      parent_id=0, order=max(i.attrs["@order"] for i in prior.values()) + 1,
                      expanded=False, scroll_x=0, scroll_y=0)
    out.mkdir()
    for name, blob in {**dusk, "MapInfos.rxdata": serialize(prior), f"Map{TOWN:03d}.rxdata": town,
                       f"Map{POST:03d}.rxdata": posto, f"Map{TRAIL:03d}.rxdata": old_trail}.items():
        (out/name).write_bytes(blob)
    need(read(dry, f"Map{POST:03d}.rxdata") == old_post and
         read(dry, f"Map{TRAIL:03d}.rxdata") == old_trail and read(base, "Data/MapInfos.rxdata") == original,
         "Previous proof or pinned base changed")


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
