"""Rebase exact POCO Decades banks onto a disposable Windows MapID runtime.

Produce an inventory-pinned delta only. Never apply to an installed runtime.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]
from server.ruby_marshal import Reader, RubyData, RubyObject, integer, loads
from stage import serialize

ARCHIVE = "dd189222d8495457a0a7b667a89eac5fcce8792e"
ROOT_SOURCE = "Data/blue-decades-poco/"
BANK = "Blue_Decades_Poco_{}"
FIELDS = ("@passages", "@priorities", "@terrain_tags")
EVENT_NAMES = {"RPG::Event", "RPG::Event::Page", "RPG::Event::Page::Condition",
               "RPG::Event::Page::Graphic", "RPG::MoveRoute", "RPG::MoveCommand", "RPG::EventCommand"}
HEX = re.compile(r"[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def ordinary(path):
    path = Path(os.path.abspath(path))
    for part in (*reversed(path.parents), path):
        s = part.lstat()
        require(not part.is_symlink() and not getattr(s, "st_file_attributes", 0) &
                getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400), f"linked path: {part}")
    return path


def read(root, rel, limit=32_000_000):
    path = ordinary(root / rel)
    require(path.is_file() and path.stat().st_size <= limit, f"invalid source: {rel}")
    raw = path.read_bytes()
    require(len(raw) <= limit, f"oversized source: {rel}")
    return raw


def tab(obj):
    require(isinstance(obj, RubyData) and obj.name == "Table" and len(obj.data) >= 20,
            "invalid RGSS tile table")
    rank, w, h, z, n = struct.unpack_from("<5I", obj.data)
    require(rank in (1, 2, 3) and n == w * h * z and len(obj.data) == 20 + 2 * n,
            "RGSS tile table dimension mismatch")
    return (rank, w, h, z), struct.unpack_from(f"<{n}H", obj.data, 20)


class MapSlotReader(Reader):
    """Locate the top-level tileset integer without rewriting other bytes."""
    span = None
    pending = False

    def read(self, depth=0):
        offset = self.i
        result = super().read(depth)
        if depth == 1:
            if self.pending:
                require(type(result) is int and self.data[offset:offset+1] == b"i" and self.span is None,
                        "noncanonical Ruby map tileset slot")
                self.span = (offset + 1, self.i)
            self.pending = isinstance(result, str) and result == "@tileset_id"
        return result


def set_slot(raw, slot):
    parser = MapSlotReader(raw)
    model = parser.read()
    require(parser.i == len(raw) and model.name == "RPG::Map" and parser.span is not None,
            "could not identify top-level Ruby map tileset slot")
    start, end = parser.span
    out = raw[:start] + integer(slot) + raw[end:]
    model.attrs["@tileset_id"] = slot
    require(loads(out) == model, "map slot patch changed unrelated native bytes")
    return out


def append_roles(old, prior, roles):
    reader = Reader(old)
    require(reader.take(1) == b"[" and reader.count() == len(prior),
            "shared tileset table isn't a plain native array")
    tail = b"".join(serialize(role)[2:] for role in roles)
    result = old[:3] + integer(len(prior) + len(roles)) + old[reader.i:] + tail
    require(loads(result) == prior + roles,
            "appending new slots changed existing Windows tileset entries")
    return result


def role_properties(role):
    names = set(role.attrs) - {"@id", "@name", "@tileset_name", *FIELDS}
    return {name: role.attrs[name] for name in names}


def atlas(raw, height):
    from PIL import Image
    with Image.open(io.BytesIO(raw)) as img:
        require(img.format == "PNG" and img.width == 256 and
                0 < img.height <= height and img.height % 32 == 0, "invalid RGSS atlas dimensions")
        return img.convert("RGBA")


def pixel(img, value):
    tile = value - 384
    x, y = tile % 8 * 32, tile // 8 * 32
    require(0 <= y and y + 32 <= img.height, f"tile {value} is outside of its atlas")
    return img.crop((x, y, x+32, y+32)).tobytes()


def verify_compaction(original, compact, source_role, target_role, source_image, target_image, map_id):
    require(original.name == compact.name == "RPG::Map", f"wrong native map class: {map_id}")
    a, b = deepcopy(original.attrs), deepcopy(compact.attrs)
    # Compare all non-graphics data including dimensions, BGM, transfer commands,
    # player/event positions, names, flags, and story code.
    a.pop("@tileset_id")
    b.pop("@tileset_id")
    shape, source = tab(a.pop("@data"))
    target_shape, target = tab(b.pop("@data"))
    require(shape == target_shape == (3, a["@width"], a["@height"], 3),
            f"geometry dimensions changed: {map_id}")
    prop1, prop2 = [tab(source_role.attrs[k])[1] for k in FIELDS], [tab(target_role.attrs[k])[1] for k in FIELDS]
    require(role_properties(source_role) == role_properties(target_role),
            f"autotile/fog/base properties changed: {map_id}")
    repeats = {}
    back = {}

    def check(old, new):
        require((old < 384) == (new < 384), f"tile kind changed: {map_id}")
        if old < 384:
            require(old == new, f"autotile variant changed: {map_id}")
        if old in repeats:
            require(repeats[old] == new, f"inconsistent tile remap: {map_id}")
            return
        require(new not in back, f"tile remap lost original identity: {map_id}")
        require(all(old < len(x) and new < len(y) and x[old] == y[new]
                    for x, y in zip(prop1, prop2)), f"tile property changed: {map_id}:{old}")
        if old >= 384:
            require(pixel(source_image, old) == pixel(target_image, new),
                    f"tile pixels differ: {map_id}:{old}")
        repeats[old] = new
        back[new] = old

    for old, new in zip(source, target, strict=True):
        check(old, new)
    for event_id, left in a["@events"].items():
        require(event_id in b["@events"], f"native event disappeared: {map_id}:{event_id}")
        right = b["@events"][event_id]
        for left_page, right_page in zip(left.attrs["@pages"], right.attrs["@pages"], strict=True):
            lgraphic, rgraphic = (page.attrs["@graphic"].attrs for page in (left_page, right_page))
            check(lgraphic["@tile_id"], rgraphic["@tile_id"])
            rgraphic["@tile_id"] = lgraphic["@tile_id"]
    require(a == b, f"non-graphic map content differs: {map_id}")
    return len(repeats)


def inventory(archive):
    data = read(archive, "manifest.json", 200_000)
    doc = json.loads(data)
    require(digest(data) == MANIFEST_SHA256, "wrong immutable mobile archive")
    overlay = ordinary(archive / "overlay")
    files = doc["overlay_sha256"]
    def load(rel, limit=2_000_000):
        raw = read(overlay, rel, limit)
        require(digest(raw) == files.get(rel), f"archived asset hash mismatch: {rel}")
        return raw
    idx, banks, role_pin = loads(load(ROOT_SOURCE + "Index.rxdata"))
    roles_raw = load(ROOT_SOURCE + "Roles.rxdata")
    require(digest(roles_raw).encode() == role_pin, "independent archive role pin mismatch")
    roles = loads(roles_raw)
    role_ids = [r.attrs["@id"] for r in roles]
    require(len(idx) == 206 and 9077 in idx and len(roles) == len(banks) == 12
            and role_ids == list(range(268, 280)) and set(role_ids) == set(banks), "invalid archive registry")
    for id_, (bank, prior, after) in idx.items():
        require(type(id_) is int and 9000 <= id_ <= 9999 and bank in banks and HEX.fullmatch(prior.decode("ascii"))
                and after.decode("ascii") == files[f"{ROOT_SOURCE}Map{id_}.rxdata"], "invalid archive map pin")
    for role in roles:
        id_ = role.attrs["@id"]
        name = BANK.format(id_)
        require(role.name == "RPG::Tileset" and role.attrs["@tileset_name"] == name.encode() and
                banks[id_].decode() == files[f"Graphics/Tilesets/{name}.png"], "invalid archive bank pin")
    return load, idx, roles


def stage(windows, archive, output):
    windows, archive = ordinary(windows), ordinary(archive)
    output = ordinary(output.parent) / output.name
    require(not os.path.lexists(output) and not output.is_relative_to(windows)
            and not output.is_relative_to(archive), "delta output must be new and outside both input trees")
    load, index, incoming_roles = inventory(archive)
    map_index = read(windows, "Data/MapInfos.rxdata")
    wins = loads(map_index)
    require(isinstance(wins, dict) and set(index) <= set(wins), "Decades native MapIDs missing from Windows")
    tilesets = read(windows, "Data/Tilesets.rxdata")
    existing = loads(tilesets)
    require(isinstance(existing, list) and 1 < len(existing) <= 512, "invalid Windows tileset table")
    archived_pixels, source_pixels, rebased = {}, {}, {}
    new_roles, writes, proof = [], {}, {}
    used = {t.attrs["@tileset_name"] for t in existing if t is not None}
    for role in incoming_roles:
        rid = role.attrs["@id"]
        name = f"Blue_Decades_Win_{rid}"
        src = f"Graphics/Tilesets/{BANK.format(rid)}.png"
        rel = f"Graphics/Tilesets/{name}.png"
        require(name.encode() not in used and not os.path.lexists(windows / rel), f"Windows bank name occupied: {name}")
        new_role = deepcopy(role)
        slot = len(existing) + len(new_roles)
        new_role.attrs.update({"@id": slot, "@tileset_name": name.encode()})
        new_roles.append(new_role)
        rebased[rid] = slot, role
        writes[rel] = (None, load(src))
        archived_pixels[rid] = atlas(writes[rel][1], 2048)

    for id_, (bank, before, after) in sorted(index.items()):
        fname = f"Map{id_}.rxdata"
        dest = f"Data/{fname}"
        current = read(windows, dest, 4_000_000)
        original_hash = digest(current)
        require(original_hash == before.decode(), f"Windows Map{id_} differs from the exact original. Refusing overwrite.")
        compact = load(ROOT_SOURCE + fname, 4_000_000)
        require(digest(compact) == after.decode(), f"incorrect compact bytes: {id_}")
        original, candidate = map(loads, (current, compact))
        original_slot = original.attrs["@tileset_id"]
        require(type(original_slot) is int and 0 < original_slot < len(existing), "invalid Windows native slot")
        win_role = existing[original_slot]
        new_slot, mobile_role = rebased[bank]
        require(candidate.attrs["@tileset_id"] == bank and win_role.name == "RPG::Tileset",
                f"native atlas ownership mismatch: {id_}")
        if original_slot not in source_pixels:
            name = win_role.attrs["@tileset_name"].decode()
            require(re.fullmatch(r"[A-Za-z0-9 _()-]+", name), "unexpected Windows source sheet name")
            source_pixels[original_slot] = atlas(read(windows, f"Graphics/Tilesets/{name}.png"), 32768 * 2)
        proof[id_] = {"windows_slot":original_slot, "mobile_bank":bank, "staged_slot":new_slot,
                      "verified_tiles":verify_compaction(original, candidate, win_role, mobile_role,
                                                         source_pixels[original_slot], archived_pixels[bank], id_)}
        writes[dest] = (original_hash, set_slot(compact, new_slot))

    result = append_roles(tilesets, existing, new_roles)
    writes["Data/Tilesets.rxdata"] = (digest(tilesets), result)
    manifest = {"source_revision": ARCHIVE, "mapinfos_unchanged_sha256": digest(map_index),
                "maps": proof, "new_roles":len(new_roles), "old_roles":len(existing),
                "files": {k:{"before_sha256": prior, "after_sha256": digest(raw), "size": len(raw)}
                          for k,(prior,raw) in sorted(writes.items())}, "activation": False}
    with TemporaryDirectory(prefix=".decades-preflight-", dir=output.parent) as temp:
        stage = Path(temp) / "verified"
        for rel, (_, raw) in writes.items():
            target = stage / "overlay" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf8")
        require(not os.path.lexists(output), "output appeared during verification")
        os.rename(stage, output)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("windows", "archive", "output"):
        parser.add_argument(f"--{k}", type=Path, required=True)
    a = parser.parse_args()
    result = stage(a.windows, a.archive, a.output)
    print(f"DECADES_WINDOWS_DELTA_ONLY {len(result['maps'])} maps {result['new_roles']} banks")


MANIFEST_SHA256 = "6c1b9559686001f2f3afb8eb90b240cf83613d8e7f3a282d1b0058073b6b6699"

if __name__ == "__main__":
    main()
