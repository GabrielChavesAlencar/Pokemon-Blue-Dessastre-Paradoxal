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


EXTRA = {"R01":"5","AQUACORDE":"5","R02":"9","FLORESTA":"24","R03":"9","SANTALUNE":"5","CENTRO":"11","GINASIO":"28"}


def extra_plans(game, folder):
    main = json.loads((folder/"KA02_CORREDOR_PROTOTIPO.json").read_bytes())
    scored = {}
    for file in ("KA02_ROTA1_AQUACORDE_TILES.json","KA02_ROTA2_FLORESTA_TILES.json","KA02_ROTA3_SANTALUNE_TILES.json"):
        data=json.loads((folder/file).read_bytes())
        assert not scored.keys() & data.keys()
        scored.update(data)
    assert set(scored)==set(EXTRA)
    maps=json.loads(load(game,"Data/blue-kanto-install.json"))["maps"]
    catalog=loads(load(game,"Data/Tilesets.rxdata"))
    for name,layout in scored.items():
        assert layout["allocates_ids"] is False and layout["new_game_spawn"] is None
        assert layout["links"]=={target:{**port,"enabled":False} for target,port in main[name]["ports"].items()}
        donor=loads(load(game,f"Data/Map{maps[EXTRA[name]]:03}.rxdata")).attrs
        sheet=catalog[donor["@tileset_id"]].attrs
        sheet_name=sheet["@tileset_name"].decode("utf8")
        assert sheet_name in {prefix+layout["sheet_role"] for prefix in ("","FRLG_Pilot_","FRLG_Preview_")}
        png=load(game,f"Graphics/Tilesets/{sheet_name}.png")
        assert png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16]==b"IHDR"
        width,height=struct.unpack_from(">II",png,16)
        assert width==256 and height%32==0
        used={i for i, in struct.iter_unpack("<H",donor["@data"].data[20:])}
        walls=main[name]["grid"]
        rows=layout["local_tile_slots"]
        assert len(rows)==len(walls)
        opened=set()
        for y,row in enumerate(rows):
            assert len(row)==len(walls[y])
            for x,stack in enumerate(row):
                assert len(stack)==2 and all(type(i) is int and (i==0 or 384 <= i < 384+8*(height//32)) for i in stack)
                assert set(stack)<=used
                masks={field(sheet["@passages"],i)&15 for i in stack if i}
                assert masks and masks<={0,15} and ((15 in masks)==(walls[y][x]=="#"))
                if 15 not in masks:
                    opened.add((x,y))
        port_tiles={tuple(row["trigger"]) for row in layout["links"].values()}
        stands={tuple(row["standing"]) for row in layout["links"].values()}
        if main[name]["optional_milestone"]:
            stands.add(tuple(main[name]["optional_milestone"]))
        assert stands<=opened-port_tiles and port_tiles<=opened
        assert all(stands<=reach(point,opened-port_tiles) for point in stands)
    return scored


def audio(volume):
    return RubyObject("RPG::AudioFile", {"@name": b"", "@volume": volume, "@pitch": 100})


def materialize(game, layouts, output, extra_folder):
    game = game.resolve(strict=True)
    output = output.resolve()
    if output.name != "kalos-native-drafts" or output.exists() or output.is_relative_to(game) or game.is_relative_to(output):
        raise ValueError("Use a fresh anonymous QA directory outside the installation.")
    verify(game, layouts)
    more = extra_plans(game, extra_folder)
    print("KALOS_KA02_INSTALLED_TILE_MASKS_OK:11", flush=True)
    catalog = json.loads(load(game, "Data/blue-kanto-install.json"))["maps"]
    links, maps = {}, {}
    sources = {**ROLES, **EXTRA}
    layouts = {**layouts, **more}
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
        if label in ROLES:
            links[label] = {name: spot for name, spot in template["links"].items()
                            if name in ROLES and spot.get("enabled", True)}
    assert sum(map(len, links.values())) == 4
    assert all(src in links[dst] for src in links for dst in links[src])
    assert not any(dst == "R01" for ports in links.values() for dst in ports)
    receipt = {"namespace": "anonymous-regional-geometry-not-installable",
               "maps": {key: sha256(data).hexdigest() for key, data in maps.items()},
               "links": links, "spawn": {"area": "QUARTO", "tile": layouts["QUARTO"]["new_game_spawn"]},
               "allocates_ids": False,
               "disabled_exits": {"VANIVILLE": ["R01"]}}
    output.mkdir()
    for key, raw in maps.items():
        (output / (key + ".rxdata")).write_bytes(raw)
    (output / "drafts.json").write_text(json.dumps(receipt, sort_keys=True) + "\n", encoding="utf8")
    rows=[]
    for label,role in EXTRA.items():
        template=layouts[label]
        # Native receipt checks a walkable standing tile plus complete bounds
        # and empty event/encounter lists for every detached extension.
        point=next(iter(template["links"].values()))["standing"]
        x,y=point
        rows.append(f"{label},{role},{len(template['local_tile_slots'][0])},{len(template['local_tile_slots'])},{x},{y},{template['local_tile_slots'][y][x][0]}")
    (output/"detached-geometry.csv").write_text("\n".join(rows)+"\n",encoding="ascii")
    print("KALOS_KA02_ANONYMOUS_MAPS_SERIALIZED:11;allocated_map_ids=0;symbolic_links=4", flush=True)


if __name__ == "__main__":
    materialize(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes()), Path(sys.argv[3]), Path(sys.argv[4]).resolve(strict=True))
