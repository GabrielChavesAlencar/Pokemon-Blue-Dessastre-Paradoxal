"""Stage 205 exact author worlds in scratch. Do not import executable events."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError

from compose_audit import binary, read_donor, sha
from geometry_compose import ASSET_NAME, compose, serialize
from hoenn_lab_inventory import QA, REV, TREE, fetch, read_entries
from hoenn_lab_package import supplementary
from projection import map_file
from verify_fixture import loads, require, text


def retrieve(rel, ledger):
    for attempt in range(3):
        try:
            fn = supplementary if rel.startswith("Graphics/") else fetch
            return rel, fn(rel, ledger)
        except (URLError, TimeoutError) as e:
            if attempt == 2 or isinstance(e, HTTPError) and e.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(2 ** attempt)


def put(root, rel, data):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("xb") as f:
        f.write(data)


def run(root, out):
    require(not root.exists() and not out.exists(), "refuse to overwrite stage")
    ledger, allowed = read_entries()
    candidate = json.loads((QA / "hoenn_lab_candidate.json").read_text(encoding="utf-8"))
    author = {r["source_id"]: r for r in candidate["maps"] if r["origin"] == "author"}
    generated = {r["source_id"]: r["id"] for r in candidate["maps"] if r["origin"] == "generated"}
    mapping = {k: r["id"] for k, r in author.items()}
    require(candidate["author_revision"] == REV and set(author) == allowed and len(author) == 205 and
            set(generated) == {140,142,164,196,256,264} and
            len(set(mapping.values()) | set(generated.values())) == 211 and
            {n for n in (*mapping.values(), *generated.values())} == set(range(2000,2211)),
            "candidate table differs from the proven split")
    source, dest = root / "source", root / "terrain"
    stock, stock_index, stock_tile_blob = read_donor()
    raw_index = fetch("Data/MapInfos.rxdata", ledger)
    raw_tiles = supplementary("Data/Tilesets.rxdata", ledger)
    require(sha(raw_index) == "7a69152de41a8b70df3199182e09d04e2f1be2db73a2ab509137571e4d8ade15" and
            sha(raw_tiles) == "6812832c71da1b6b27585f45212135afcd74bd578e5127caa4d5296ee1126a9b",
            "source control bytes changed")
    index, palettes = loads(raw_index), loads(raw_tiles)
    require(len(index) == 373 and allowed <= set(index), "wrong source map index")
    controls = {"Data/MapInfos.rxdata": raw_index, "Data/Tilesets.rxdata": raw_tiles}
    for rel, raw in controls.items():
        put(source, rel, raw)
    palettes_used, source_digests, graphics, parents = Counter(), {}, set(), {}
    expectation = {}
    for key, row in author.items():
        rel = "Data/" + map_file(key)
        require(ledger[rel]["sha"] == row["blob"] and ledger[rel]["size"] == row["size"], rel + " candidate mismatch")
        expectation[rel] = key
        parent = index[key].attrs["@parent_id"]
        require(type(parent) is int and parent >= 0 and (parent == 0 or parent in index), "invalid original parent")
        parents[key] = parent
    with ThreadPoolExecutor(max_workers=6) as pool:
        for rel, raw in pool.map(lambda rel: retrieve(rel, ledger), expectation):
            m = loads(raw)
            require(m.name == "RPG::Map" and m.attrs["@width"] > 0 and m.attrs["@height"] > 0
                    and m.attrs["@data"].name == "Table", rel + " invalid terrain")
            palettes_used[m.attrs["@tileset_id"]] += 1
            source_digests[expectation[rel]] = sha(raw)
            put(source, rel, raw)
        for tid in palettes_used:
            require(type(tid) is int and 0 < tid < len(palettes) and palettes[tid].attrs["@id"] == tid, "invalid source tileset")
            attrs = palettes[tid].attrs
            names = [("Tilesets", text(attrs["@tileset_name"]))] + [
                ("Autotiles", text(n)) for n in attrs["@autotile_names"] if n]
            for kind, name in names:
                require(ASSET_NAME.fullmatch(name) and name not in (".", "..") and not name.endswith((".", " ")),
                        f"unreviewed asset name {name!r}")
                graphics.add(f"Graphics/{kind}/{name}.png")
        require(graphics <= ledger.keys(), "missing allowed palette asset: " + ", ".join(sorted(graphics - ledger.keys())))
        for rel, raw in pool.map(lambda rel: retrieve(rel, ledger), sorted(graphics)):
            put(source, rel, raw)
    for key in parents:
        ancestry, node = {key}, parents[key]
        while node in parents:
            require(node not in ancestry, f"projected parent cycle at {key}")
            ancestry.add(node)
            node = parents[node]
    stock_tiles = binary(stock_tile_blob)
    samples = [{"region": "hoenn", "source_id": k, "lab_id": mapping[k]} for k in sorted(mapping)]
    staged = compose({"hoenn": source}, {"samples": samples}, stock_index, stock_tiles, dest)
    contents = staged.pop("contents")
    combined = loads(contents["Data/MapInfos.rxdata"])
    for key, dst in mapping.items():
        combined[dst].attrs["@parent_id"] = mapping.get(parents[key], 0)
    contents["Data/MapInfos.rxdata"] = serialize(combined)
    p = dest / "Data/MapInfos.rxdata"
    p.write_bytes(contents["Data/MapInfos.rxdata"])
    final_idx = loads(p.read_bytes())
    require(len(final_idx) == len(stock) + 205 and all(final_idx[k] == v for k, v in stock.items()) and
            set(final_idx) - set(stock) == set(mapping.values()) and
            all(final_idx[dst].attrs["@parent_id"] == mapping.get(parents[k], 0) for k, dst in mapping.items()),
            "projected map hierarchy mismatch")
    require(staged["stock_index_preserved"] == 207 and staged["new_palettes"] == len(palettes_used) and
            len(staged["maps"]) == 205 and
            {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()} == set(contents),
            "physical terrain stage mismatch")
    for rel, raw in contents.items():
        require((dest / rel).read_bytes() == raw, rel + " failed write verification")
        if re.fullmatch(r"Data/Map[0-9]+\.rxdata", rel):
            v = loads(raw).attrs
            require(v["@events"] == {} and v["@encounter_list"] == [] and not v["@autoplay_bgm"] and not v["@autoplay_bgs"],
                    rel + " not inert")
    marker = "MAPID_HOENN_HR05A_205_AUTHOR_TERRAINS_STAGED_OK"
    report = {"marker": marker, "source": REV, "tree": TREE, "author_terrains_staged": len(mapping),
              "main_game_changed": False, "native_played_by_this_workflow": 0, "events_imported": False,
              "generated_reserved_not_built": generated, "author_source_sha256": source_digests,
              "per_terrain": staged["maps"], "stage_sha256": {k: sha(v) for k, v in contents.items()},
              "projected_parents": {mapping[k]: mapping.get(parent, 0) for k, parent in parents.items()},
              "stock_unchanged": len(stock), "stock_palettes_unchanged": staged["stock_palettes_preserved"],
              "new_palettes": staged["new_palettes"], "graphics": staged["graphics"]}
    with out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")
    print(marker, "author=205 stock=207 generated_pending=6")


if __name__ == "__main__":
    run(*(Path(p) for p in sys.argv[1:]))
