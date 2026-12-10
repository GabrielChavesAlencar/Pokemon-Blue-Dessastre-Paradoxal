"""Create anonymous Kalos map data in a fresh runner folder, not the game."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from check_opening_tiles import field, load, reach, verify
from server.ruby_marshal import RubyData, RubyObject, loads
from stage import serialize

ROLES = {"QUARTO": "7", "TERREO": "7", "VANIVILLE": "5"}

def audio(volume):
    return RubyObject("RPG::AudioFile", {"@name": b"", "@volume": volume, "@pitch": 100})


def materialize(game, layouts, output):
    game = game.resolve(strict=True)
    output = output.resolve()
    if output.name != "kalos-native-drafts" or output.exists() or output.is_relative_to(game) or game.is_relative_to(output):
        raise ValueError("Use a fresh anonymous QA directory outside the installation.")
    verify(game, layouts)
    catalog = json.loads(load(game, "Data/blue-kanto-install.json"))["maps"]
    links, maps = {}, {}
    sources = ROLES
    for label, role in sources.items():
        src = loads(load(game, f"Data/Map{catalog[role]:03}.rxdata"))
        template = layouts[label]
        layers = template["local_tile_slots"]
        height, width = len(layers), len(layers[0])
        table = [0] * (3 * width * height)
        for y, row in enumerate(layers):
            for x, entry in enumerate(row):
                stack = [entry] if type(entry) is int else entry
                assert len(stack) <= 3
                for z, tile in enumerate(stack):
                    table[x + y*width + z*width*height] = tile
        body = struct.pack("<5i", 3, width, height, 3, len(table))
        body += struct.pack(f"<{len(table)}H", *table)
        draft = RubyObject("RPG::Map", {
            "@width": width, "@height": height, "@tileset_id": src.attrs["@tileset_id"],
            "@data": RubyData("Table", body), "@events": {}, "@encounter_list": [],
            "@encounter_step": 30, "@autoplay_bgm": False, "@autoplay_bgs": False,
            "@bgm": audio(100), "@bgs": audio(80),
        })
        # Geometry and tileset index are native; all links remain symbolic until
        # integration can supply real MapIDs. No story or events are copied.
        maps[label] = serialize(draft)
        links[label] = {name: {"trigger":v["trigger"],"standing":v["standing"]}
                        for name,v in template["links"].items() if name in ROLES}
    assert sum(map(len, links.values())) == 4
    assert all(src in links[dst] for src in links for dst in links[src])
    # Receipts describe QA portals only. They do not enable any product
    # event, put any new ID in a registry, or advertise a public start.
    receipt = {"namespace": "anonymous-regional-geometry-not-installable",
               "maps": {key: sha256(data).hexdigest() for key, data in maps.items()},
               "links": links, "spawn": {"area": "QUARTO", "tile": layouts["QUARTO"]["new_game_spawn"]},
               "allocates_ids": False}
    output.mkdir()
    for key, raw in maps.items():
        (output / (key + ".rxdata")).write_bytes(raw)
    (output / "drafts.json").write_text(json.dumps(receipt, sort_keys=True) + "\n", encoding="utf8")
    print("KALOS_PILOT_GEOMETRY:3;reserved=0;links=4",flush=True)

if __name__ == "__main__":
    materialize(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes()), Path(sys.argv[3]))
