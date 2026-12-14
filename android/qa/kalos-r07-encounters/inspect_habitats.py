#!/usr/bin/env python3
"""Inspect authenticated R07 assets and optionally emit an isolated runtime candidate."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

from build_overlay import digest, replace_once, require

FILES = {
    "Data/Map5112.rxdata": "46a67899c217bd8d20af1f4d9b676c6f497b3e3d732da94ab4adac5fb8019281",
    "Data/Map5113.rxdata": "802ba86f5016aab6c55dc2cc7e7fbf5a46ec59cc387e590b7bb5134c59804f5c",
    "Data/Tilesets.rxdata": "b331d589e6671d8080f2bed75e8fbc56f0a2af8669c7eef58359eac0d4dcc569",
    "Graphics/Tilesets/QA_Kalos_R07_5112.png": "c2265908b1f8eacb5db54e8bd3c2c81ffe85813ca27f4cbc0c525abf6fd69d92",
    "Graphics/Tilesets/QA_Kalos_R07_5113.png": "a1957155a7d872a257b062bb81a202b36cb6863928b8ac515b4c142fe31d7c71",
    "Data/blue-kalos-android-port/KalosAndroidXYRuntime.rb": "5620ce66fd5c15d0315750aa69124046a6e24b541013e3f2b707b42b8945a8f9",
}
KINDS = {"tall_grass": "Land", "yellow_flowers": "KalosYellowFlowers",
         "purple_flowers": "KalosPurpleFlowers"}
EXCLUDED = {"road", "bridge", "ordinary_lawn"}


class MarshalRead:
    """Data-only subset of RGSS Marshal; never instantiates Ruby objects."""
    def __init__(self, data):
        self.data, self.i, self.objects, self.symbols = data, 0, [], []

    def take(self, n):
        require(0 <= n <= len(self.data) - self.i, "Marshal range error")
        out = self.data[self.i:self.i + n]
        self.i += n
        return out

    def number(self):
        n = int.from_bytes(self.take(1), "little", signed=True)
        if n == 0:
            return 0
        if n > 4:
            return n - 5
        if n < -4:
            return n + 5
        return int.from_bytes(self.take(abs(n)), "little") - (1 << (8 * -n) if n < 0 else 0)

    def count(self):
        n = self.number()
        require(0 <= n <= len(self.data) - self.i, "Marshal count error")
        return n

    def value(self):
        kind = self.take(1)
        if kind == b"0":
            return None
        if kind in (b"T", b"F"):
            return kind == b"T"
        if kind == b"i":
            return self.number()
        if kind in (b'"', b":", b"f"):
            value = self.take(self.count())
            (self.symbols if kind == b":" else self.objects).append(value)
            return value
        if kind in (b"@", b";"):
            seq = self.symbols if kind == b";" else self.objects
            i = self.number()
            require(0 <= i < len(seq), "Marshal reference error")
            return seq[i]
        if kind == b"I":
            value = self.value()
            for _ in range(self.count()):
                self.value()
                self.value()
            return value
        if kind == b"u":
            value = (self.value(), self.take(self.count()))
            self.objects.append(value)
            return value
        if kind == b"[":
            value = []
            self.objects.append(value)
            for _ in range(self.count()):
                value.append(self.value())
            return value
        if kind in (b"o", b"{", b"}"):
            value = {}
            if kind == b"o":
                value[b"class"] = self.value()
            self.objects.append(value)
            for _ in range(self.count()):
                k = self.value()
                value[k] = self.value()
            if kind == b"}":
                self.value()
            return value
        raise ValueError(f"Unsupported Marshal tag: {kind!r}")

    def read(self):
        require(self.take(2) == bytes((4, 8)), "Marshal v4.8 expected")
        value = self.value()
        require(self.i == len(self.data), "Unexpected trailing Marshal bytes")
        return value


def table(value):
    name, data = value
    require(name == b"Table" and len(data) >= 20, "Invalid RGSS Table")
    dimensions, width, height, depth, count = struct.unpack_from("<5I", data)
    require(dimensions in (1, 2, 3) and width * height * depth == count
            and len(data) == 20 + 2 * count, "Invalid RGSS Table shape")
    return (width, height, depth), tuple(x[0] for x in struct.iter_unpack("<H", data[20:]))


def verify(p):
    require(p.is_file() and not p.is_symlink(), f"Missing verified file: {p.name}")
    return p.read_bytes()


def image(root):
    data = {name: verify(root / name) for name in FILES}
    for name, blob in data.items():
        require(sha256(blob).hexdigest() == FILES[name], f"Authenticated digest mismatch: {name}")
    return data


def inspect(data, map_id, sheets):
    m = MarshalRead(data[f"Data/Map{map_id}.rxdata"]).read()
    require(m[b"class"] == b"RPG::Map" and m[b"@tileset_id"] == {5112: 232, 5113: 233}[map_id],
            "Unexpected map or tileset identity")
    sheet = sheets[m[b"@tileset_id"]]
    atlas = f"QA_Kalos_R07_{map_id}"
    require(sheet[b"@tileset_name"] == atlas.encode(), "Unexpected tileset sheet")
    shape, tiles = table(m[b"@data"])
    w, h, z = shape
    require((w, h, z) == (m[b"@width"], m[b"@height"], 3), "Unexpected native map dimensions")
    _, tags = table(sheet[b"@terrain_tags"])
    _, passable = table(sheet[b"@passages"])
    events = {(e[b"@x"], e[b"@y"]) for e in m[b"@events"].values()}
    png = data[f"Graphics/Tilesets/{atlas}.png"]
    require(png[:8] == bytes.fromhex("89504e470d0a1a0a") and png[12:16] == b"IHDR",
            "Invalid atlas PNG")
    pw, ph = struct.unpack_from(">II", png, 16)
    require(pw % 8 == 0 and ph % (pw // 8) == 0, "Unexpected native eight-column atlas")
    span = pw // 8
    cells = {}
    for y in range(h):
        for x in range(w):
            stack = tuple(tiles[x + w*y + w*h*layer] for layer in range(z))
            top = next((v for v in reversed(stack) if v), 0)
            if top >= 384 and top < len(passable):
                require((top - 384) // 8 < ph // span, "Atlas tile lies outside PNG")
            cells[x, y] = (stack, top, top >= 384 and top < len(passable)
                            and not any(t and (t >= len(passable) or passable[t] & 15 == 15)
                                        for t in stack) and (x, y) not in events)
    print(f"Map{map_id}: {w}x{h}, tileset={m[b'@tileset_id']}, tags={dict(Counter(tags))}, "
          f"event_cells={len(events)}, atlas={pw}x{ph}")
    return cells


def approved(cells, manifest):
    # Pixels/role review is external: a list of coordinates alone cannot certify meaning.
    require(set(manifest) == {"allow", "exclude"}, "Missing inspected role evidence")
    out, seen, role, forbidden = {}, set(), {}, set()
    for intent, kinds in (("allow", KINDS), ("exclude", EXCLUDED)):
        group = manifest[intent]
        require(isinstance(group, list) and (group or intent == "allow"), f"Review lacks {intent} evidence")
        for witness in group:
            require(set(witness) == {"role", "x", "y", "tile", "stack"}, "Invalid witness shape")
            name = witness["role"]
            xy = witness["x"], witness["y"]
            require(name in kinds and all(type(v) is int for v in xy) and xy in cells and xy not in seen,
                    f"Unknown or reused map cell: {xy!r}")
            seen.add(xy)
            stack, tile, dry = cells[xy]
            require(tuple(witness["stack"]) == stack and witness["tile"] == tile and tile >= 384,
                    f"Tile-stack evidence differs at {xy}")
            if intent == "exclude":
                forbidden.add(tile)
                continue
            require(dry and (tile not in role or role[tile] == name),
                    f"Blocked or multiply classified tile at {xy}")
            role[tile] = name
            out[xy] = KINDS[name]
    require(not forbidden.intersection(role), "An approved tile is shared with a reviewed road, bridge or lawn")
    return out


def candidate(runtime, coordinates):
    decl = ["  R07_VERIFIED_HABITATS = {"]
    for map_id in (5112, 5113):
        decl.append(f"    {map_id} => {{")
        for (x, y), kind in sorted(coordinates[map_id].items(), key=lambda item: item[0][::-1]):
            decl.append(f"      [{x}, {y}].freeze => :{kind},")
        decl.append("    }.freeze,")
    decl.append("  }.freeze")
    marker = b"  module TerrainEncounters"
    body = ("\n".join(decl) + "\n\n").encode("ascii")
    out = replace_once(runtime, marker, body + marker)
    witness = b"      route = BlueKalosXYEncounters::ROUTE_HABITATS[$game_map.map_id]"
    block = b"""      if (r07 = BlueKalosXYEncounters::R07_VERIFIED_HABITATS[$game_map.map_id])
        signed_type = r07[[$game_player.x, $game_player.y]]
        return (signed_type if signed_type && has_encounter_type?(signed_type))
      end
"""
    return replace_once(out, witness, block + witness)


def main():
    parser = ArgumentParser()
    parser.add_argument("readback", type=Path, help="separate, read-only copy of the exact authenticated inputs")
    parser.add_argument("--review", type=Path, help="audited JSON, never generated from current map visibility")
    parser.add_argument("--candidate", type=Path, help="new output file only, not game directory")
    args = parser.parse_args()
    require(bool(args.review) == bool(args.candidate), "A review and a new candidate path are both required")
    data = image(args.readback)
    sheets = MarshalRead(data["Data/Tilesets.rxdata"]).read()
    cells = {m: inspect(data, m, sheets) for m in (5112, 5113)}
    if args.review:
        require(not args.candidate.resolve().is_relative_to(args.readback.resolve()), "Candidate must stay outside readback")
        review = json.loads(args.review.read_text(encoding="utf-8"))
        require(set(review) == {"5112", "5113"}, "Review must cover both authenticated map IDs")
        coords = {m: approved(cells[m], review[str(m)]) for m in cells}
        path = "Data/blue-kalos-android-port/KalosAndroidXYRuntime.rb"
        require(any("Land" in route.values() for route in coords.values()), "No confirmed tall grass in either map")
        result = candidate(data[path], coords)
        with args.candidate.open("xb") as file:
            file.write(result)
        print(f"R07_HABITAT_CANDIDATE {digest(result).decode()}; runtime rehearsal and seals still required")
    else:
        print("R07_EXACT_INPUTS_VALID; ART_REVIEW_PENDING")


if __name__ == "__main__":
    main()
