"""Stage exact dual-region terrain only in scratch; unresolved donor scripts stay out."""
from copy import deepcopy
import os
from pathlib import Path
import re
import sys
from struct import unpack

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/regions"))
from stage import serialize  # noqa: E402
from projection import map_file
from verify_fixture import loads, text, require

ASSET_NAME = re.compile(r"[A-Za-z0-9 _().-]{1,100}\Z")


def compose(frontiers, plan, stock_info_raw, stock_tiles_raw, output):
    base_info, base_tiles = loads(stock_info_raw), loads(stock_tiles_raw)
    infos, palettes = deepcopy(base_info), deepcopy(base_tiles)
    old_order = max(r.attrs["@order"] for r in infos.values())
    files, cache = {}, {}
    out_hashes = {}
    unused_missing = []
    for row in plan["samples"]:
        region, src, dest = row["region"], row["source_id"], row["lab_id"]
        source = frontiers[region]
        meta = loads((source / "Data/MapInfos.rxdata").read_bytes())
        tiles = loads((source / "Data/Tilesets.rxdata").read_bytes())
        require(dest not in infos and f"Data/{map_file(dest)}" not in files, "occupied map")
        old_map = loads((source / "Data" / map_file(src)).read_bytes())
        candidate = deepcopy(old_map)
        tile_id = old_map.attrs["@tileset_id"]
        identity = (region, tile_id)
        prefix = "BlueLab_" + region + "_"
        def asset(kind, value):
            name = text(value)
            if not name:
                return b""
            require(ASSET_NAME.fullmatch(name) and name not in (".", ".."), "unreviewed graphic name")
            local = source / "Graphics" / kind / (name + ".png")
            require(local.is_file() and not local.is_symlink() and local.resolve().is_relative_to(source.resolve()),
                    f"required local palette asset missing: {kind}/{name}")
            png = local.read_bytes()
            require(16 < len(png) < 4_000_000 and png.startswith(b"\x89PNG\r\n\x1a\n"), "bad PNG")
            rel = f"Graphics/{kind}/{prefix}{name}.png"
            require(rel not in files or files[rel] == png, "palette name collision")
            files[rel] = png
            return (prefix + name).encode("ascii")
        if identity not in cache:
            palette = deepcopy(tiles[tile_id])
            ix = len(palettes)
            palette.attrs["@id"] = ix
            palette.attrs["@name"] = prefix.encode("ascii") + palette.attrs["@name"]
            palette.attrs["@tileset_name"] = asset("Tilesets", palette.attrs["@tileset_name"])
            names = []
            for slot, f in enumerate(palette.attrs["@autotile_names"]):
                if region == "johto" and slot == 6 and text(f) == "R49Water":
                    # The exact author archive omits this PNG; ignore only
                    # after every sample under the same palette proves zero use.
                    names.append(b"")
                    unused_missing.append("johto:Autotiles/R49Water.png")
                else:
                    names.append(asset("Autotiles", f))
            palette.attrs["@autotile_names"] = names
            for key in ("@panorama_name","@fog_name","@battleback_name"):
                palette.attrs[key] = b""
            cache[identity] = ix
            palettes.append(palette)
            for field in ("@passages","@priorities","@terrain_tags"):
                require(palette.attrs[field] == tiles[tile_id].attrs[field], "palette collision mechanics changed")
        if region == "johto" and text(tiles[tile_id].attrs["@autotile_names"][6]) == "R49Water":
            cells = old_map.attrs["@data"].data[20:]
            require(not any(336 <= n < 384 for n in unpack(f"<{len(cells)//2}H", cells)),
                    "missing R49Water artwork is used in this map; not staged")
        candidate.attrs["@tileset_id"] = cache[identity]
        # This is explicitly a geometry candidate. Donor script/quest/warp
        # ownership has not been approved; do not run or guess those events.
        candidate.attrs["@events"] = {}
        candidate.attrs["@encounter_list"] = []
        candidate.attrs["@autoplay_bgm"] = candidate.attrs["@autoplay_bgs"] = False
        for kind in ("@bgm","@bgs"):
            candidate.attrs[kind].attrs["@name"] = b""
        require(candidate.attrs["@data"] == old_map.attrs["@data"], "terrain bytes changed")
        files[f"Data/{map_file(dest)}"] = serialize(candidate)
        source_info = deepcopy(meta[src])
        source_info.attrs["@parent_id"] = 0
        old_order += 1
        source_info.attrs["@order"] = old_order
        source_info.attrs["@name"] = prefix.encode("ascii") + source_info.attrs["@name"]
        infos[dest] = source_info
        out_hashes[dest] = {"region":region, "source_map":src, "staged_palette":cache[identity],
                            "unported_event_count":len(old_map.attrs["@events"]),
                            "terrain_unchanged":True}
    require(all(infos[k] == v for k,v in base_info.items()) and palettes[:len(base_tiles)] == base_tiles,
            "legacy records changed")
    files["Data/MapInfos.rxdata"] = serialize(infos)
    files["Data/Tilesets.rxdata"] = serialize(palettes)
    require(len(set(x.casefold() for x in files)) == len(files), "case-insensitive destination conflict")
    require(not output.exists(), "output path is not a fresh scratch folder")
    output.mkdir()
    for rel, raw in sorted(files.items()):
        target = output / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    return {"maps":out_hashes, "stock_index_preserved":len(base_info), "stock_palettes_preserved":len(base_tiles),
            "new_palettes":len(cache), "graphics":len([f for f in files if f.startswith("Graphics/")]),
            "contents":files, "known_missing_unused_art":unused_missing}
