"""Inspect a detached M03 Data overlay. Never install, start the game or read saves."""
import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from server.ruby_marshal import RubyData, RubyObject, loads, text
from baseline import canonical_id

IDS = (999, 1000, 1001, 5000, 9000, 9999, 10000)
MAP_LIKE = re.compile(r"map[0-9].*\.rxdata", re.ASCII | re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plain(path):
    require(not path.is_symlink() and path.is_file(), f"not a plain input: {path.name}")
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_index(data):
    out = loads(data)
    require(isinstance(out, dict), "MapInfos must contain a hash")
    for k, v in out.items():
        require(type(k) is int and 0 < k <= 10000 and
                isinstance(v, RubyObject) and v.name == "RPG::MapInfo", "invalid index row")
    return out


def verify(stock, overlay, expected_stock_index):
    stock_data, overlay_data = stock / "Data", overlay / "Data"
    require(not stock.is_symlink() and not overlay.is_symlink(), "linked roots forbidden")
    roots = stock.resolve(), overlay.resolve()
    require(roots[0] != roots[1] and roots[0] not in roots[1].parents
            and roots[1] not in roots[0].parents, "overlay must be detached")
    require(all(p.is_dir() and not p.is_symlink() for p in (stock_data, overlay_data)),
            "need separate plain Data directories")
    raw = plain(stock_data / "MapInfos.rxdata").read_bytes()
    require(digest(raw) == expected_stock_index, "unexpected stock index digest")
    before = read_index(raw)
    maps = {canonical_id("Data/" + plain(p).name) for p in stock_data.iterdir()
            if MAP_LIKE.fullmatch(p.name)}
    require(maps == set(before), "stock filenames and index disagree")
    require(not set(IDS).intersection(before), "pilot ID overlaps a stock map")
    paths = {f"Map{map_id:03d}.rxdata" for map_id in IDS} | {"MapInfos.rxdata"}
    require({p.name for p in overlay_data.iterdir()} == paths, "unexpected overlay files")
    after = read_index(plain(overlay_data / "MapInfos.rxdata").read_bytes())
    require(set(after) == set(before) | set(IDS), "merged index contains missing or extra IDs")
    require([k for k in after if k in before] == list(before)
            and all(after[k] == before[k] for k in before), "stock index entry changed")

    hashes = {}
    link_count = 0
    for i, map_id in enumerate(IDS):
        info = after[map_id].attrs
        require(info.get("@parent_id") == (0 if i == 0 else IDS[0]), "wrong pilot parent")
        data = plain(overlay_data / f"Map{map_id:03d}.rxdata").read_bytes()
        obj = loads(data)
        require(isinstance(obj, RubyObject) and obj.name == "RPG::Map", "wrong map class")
        m = obj.attrs
        require((m.get("@width"), m.get("@height"), m.get("@tileset_id")) == (16, 12, 27),
                "unexpected pilot geometry or palette")
        grid = m.get("@data")
        require(isinstance(grid, RubyData) and grid.name == "Table" and
                grid.data == struct.pack("<5I", 3, 16, 12, 3, 576)
                + struct.pack("<H", 384)*192 + bytes(768), "unexpected pilot terrain bytes")
        require(not m.get("@encounter_list") and not m.get("@autoplay_bgm")
                and not m.get("@autoplay_bgs"), "non-pilot encounters or audio")
        expected = {3: (5, 5, 123, ["A", 0])}
        if i > 0:
            expected[2] = (2, 6, 201, [0, IDS[i-1], 11, 6, 4, 0])
        if i + 1 < len(IDS):
            expected[1] = (12, 6, 201, [0, IDS[i+1], 3, 6, 6, 0])
        require(set(m["@events"]) == set(expected), "unexpected event IDs")
        for event_id, (x, y, code, args) in expected.items():
            event = m["@events"][event_id].attrs
            require((event["@id"], event["@x"], event["@y"]) == (event_id, x, y),
                    "event identity or coordinates changed")
            page, = event["@pages"]
            page = page.attrs
            require(page["@trigger"] == 0 and
                    text(page["@graphic"].attrs["@character_name"]) == "Object_Cut",
                    "pilot event must use the intended static action and stock graphic")
            first, last = (c.attrs for c in page["@list"])
            actual = [text(v) if isinstance(v, bytes) else v for v in first["@parameters"]]
            require(first["@indent"] == last["@indent"] == 0 and first["@code"] == code and
                    actual == args and last["@code"] == 0 and last["@parameters"] == [],
                    "reviewed pilot event commands changed")
            link_count += code == 201
        hashes[str(map_id)] = digest(data)
    return {"marker": "MAPID_M03_OVERLAY_STRUCTURE_OK", "joiPlayNative": False,
            "stock_count": len(before), "stock_index_sha256": expected_stock_index,
            "map_count": len(hashes), "transfer_count": link_count, "map_sha256": hashes}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stock", type=Path)
    p.add_argument("overlay", type=Path)
    p.add_argument("expected_stock_index_sha256")
    a = p.parse_args()
    print(json.dumps(verify(a.stock, a.overlay, a.expected_stock_index_sha256), sort_keys=True))


if __name__ == "__main__":
    main()
