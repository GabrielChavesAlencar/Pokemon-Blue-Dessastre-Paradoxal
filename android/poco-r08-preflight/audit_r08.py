"""Read-only canonical Android Route 8 audit; no game scripts or saves loaded."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import struct
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from server.ruby_marshal import loads, text

DELTA_HASH = "ac9252d9b986ececdd53ff2e9ee26f7bd0000e71b532af35a8b8631c0bcfbd72"
PINS = {
    5011: "f464fa9edd8a1216a89975e297cbd943e3cbe0b29ce14b5d092d5a8a544276c8",
    5016: "ff2c80a327e31a06bf279cf0db2c763922881fa35c7db662108c272f8c0990aa",
    5025: "e40df7cd755e96abe9ecb68f96ae18de5183ce27f8c323e7eaa435ebdf48cbc0",
    5045: "96f55878ee628bf3076dfa3c4c8f0384bdeab55eaba6c2e99f49bbc5e11f26f9",
    5114: "431059edf2305dbc522882366d98dcc757796616beb431385a4f0b14fe9eb106",
    5115: "f5f2d9bc3c64e9ce24951e390759876337962d4cc79411a57000c64f069e03bb",
}
TABLES = "Data/Tilesets.rxdata"
INDEX = "Data/MapInfos.rxdata"
COAST = "Data/blue-mapid-kalos-r08-stage/KalosCyllage.rb"
MAP_PATHS = {i: f"Data/Map{i}.rxdata" for i in PINS}
DX = ((1, 0, 4, 2), (-1, 0, 2, 4), (0, 1, 1, 8), (0, -1, 8, 1))
MASK = {
    int(i): {tuple(cell) for cell in cells}
    for i, cells in json.loads((HERE / "r08-approved-walk-mask.json").read_text())["walk_masks"].items()
}

def need(value, reason):
    if not value:
        raise ValueError(reason)

def digest(body):
    return hashlib.sha256(body).hexdigest()

def at(table, index):
    return struct.unpack_from("<H", table.data, 20 + 2 * index)[0]

def event_codes(event, wanted_code):
    for page in event.attrs["@pages"]:
        for cmd in page.attrs["@list"]:
            if cmd.attrs["@code"] == wanted_code:
                yield cmd.attrs["@parameters"]

class Map:
    def __init__(self, data, tilesets):
        a = loads(data).attrs
        self.w, self.h = a["@width"], a["@height"]
        self.data = a["@data"]
        self.tiles = tilesets[a["@tileset_id"]].attrs
        self.events = [((e.attrs["@x"], e.attrs["@y"]), i, e) for i, e in a["@events"].items()]
        self.actors = {xy for xy, _, e in self.events if any(not p.attrs["@through"] for p in e.attrs["@pages"])}
    def tile(self, x, y, z):
        return at(self.data, x + y*self.w + z*self.w*self.h)
    def accepts(self, x, y, bit):
        for z in (2, 1, 0):
            tile = self.tile(x, y, z)
            if not tile or at(self.tiles["@terrain_tags"], tile) in (13, 15):
                continue
            flags = at(self.tiles["@passages"], tile)
            if flags & bit or flags & 15 == 15:
                return False
            if not at(self.tiles["@priorities"], tile):
                return True
        return True
    def walk(self, start):
        need(start not in self.actors and self.accepts(*start, 15), f"blocked arrival {start}")
        seen = {start: 0}
        q = deque([start])
        while q:
            x, y = q.popleft()
            for dx, dy, outgoing, incoming in DX:
                d = x + dx, y + dy
                if (0 <= d[0] < self.w and 0 <= d[1] < self.h and d not in seen
                    and d not in self.actors and self.accepts(x, y, outgoing) and self.accepts(*d, incoming)):
                    seen[d] = seen[(x, y)] + 1
                    q.append(d)
        return seen
    def transfer(self, xy, dest):
        for loc, _, event in self.events:
            if loc == xy and any(args[:4] == [0, *dest] for args in event_codes(event, 201)):
                return event
        raise ValueError(f"native transfer missing: {xy} -> {dest}")
    def inbound(self, dest):
        return [
            loc for loc, _, event in self.events
            if any(args[:4] == [0, *dest] for args in event_codes(event, 201))
        ]

def audit(files, match_manifest):
    for p, sha in match_manifest.items():
        if p in files:
            need(digest(files[p]) == sha, f"changed revision: {p}")
    for i, p in MAP_PATHS.items():
        if p in files:
            need(digest(files[p]) == PINS[i], f"wrong Route 8 family revision Map{i}")
    tiles = loads(files[TABLES])
    index = loads(files[INDEX])
    for i in PINS:
        need(i in index, f"map absent from native index: {i}")
    maps = {i: Map(files[p], tiles) for i, p in MAP_PATHS.items() if p in files}
    am, aq, baix = (maps[i] for i in (5011, 5016, 5115))
    am.transfer((26, 0), (5114, 49, 80))
    am.transfer((9, 7), (5016, 10, 13))
    aq.transfer((10, 0), (5115, 36, 80))
    aq.transfer((10, 14), (5011, 9, 8))
    need((10, 0) in aq.walk((10, 13)) and (10, 14) in aq.walk((10, 1)), "Aquarium passage")
    need((26, 0) in am.walk((9, 8)) and (9, 7) in am.walk((26, 1)), "Ambrette passage")
    need((baix.w, baix.h) == (60, 82), "Baixa dimensions")
    baix.transfer((36, 81), (5016, 10, 1))
    gate = baix.transfer((31, 0), (5045, 58, 78))
    conditional = ["BlueKalosCyllage.coast_open?"]
    need(any(any(text(a) in conditional for a in args) for args in event_codes(gate, 111)), "Cyllage story guard absent")
    need(any(any("BlueKalosCyllage.coast_blocked" in text(a) for a in args) for args in event_codes(gate, 355)),
         "Cyllage blocked dialogue absent")
    seen = baix.walk((36, 80))
    need(seen.get((31, 1)) == 104 and seen.get((31, 0)) == 105, "Baixa dry corridor")
    need(MASK[5115] - set(seen) == {(36, 64), (40, 55)} and not set(seen)-MASK[5115], "Baixa signed mask mismatch")
    need({(36, 64), (40, 55)} <= baix.actors, "Baixa signed mask exceptions are not NPCs")
    rock = next((e for xy, i, e in baix.events if i == 7301 and xy == (28, 22)), None)
    need(rock is not None and (29, 22) in seen and any(
        any("BlueKalosRockSmash.smash" in text(a) for a in p) for p in event_codes(rock, 355)), "Rock Smash approach")
    print("R08_BAIXA_STATIC_PASS approved_mask=188 dry_reachable=186 npc_cells=2 steps_to_cyllage_gate=105")
    missing = [p for p in MAP_PATHS.values() if p not in files]
    if COAST not in files:
        missing.append(COAST)
    if missing:
        print("R08_NATIVE_PREFLIGHT_BLOCKED missing=" + ",".join(missing))
        return False
    alto, cave, cy = (maps[i] for i in (5114, 5025, 5045))
    need((alto.w, alto.h) == (60, 82), "Alta dimensions")
    alto_to_am = alto.inbound((5011, 26, 1))
    alto_to_cave = [(loc, e) for loc, _, e in alto.events if any(
        args[:2] == [0, 5025] for args in event_codes(e, 201))]
    need(alto_to_am == [(49, 81)] and [v[0] for v in alto_to_cave] == [(59, 8)], "Alta gate placement")
    need(alto.walk((58, 8)).get((49, 80)) == 95, "Alta approved dry corridor")
    need(cave.inbound((5114, 58, 8)), "Connecting Cave return to Alta")
    need(cy.inbound((5115, 31, 1)), "Cyllage return to Baixa")
    print("R08_NATIVE_STATIC_PASS gameplay_tested=false saves_read=0 writes=0")
    return True

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-root", type=Path,
                        help="directory containing a read-only mirror of the precise Android Data tree, no saves needed")
    args = parser.parse_args()
    mirror = HERE.parent / "poco-20261213"
    manifest = json.loads((mirror / "manifest.json").read_text(encoding="utf8"))
    stamps = {p: v["sha256"] for p, v in manifest["files"].items() if p in (TABLES, INDEX)}
    stamps[COAST] = "c9052ccdd31654b8662f4ff7b6b9388e4c9796778d82776b7d8e9ff408ef45c3"
    wanted = {*MAP_PATHS.values(), TABLES, INDEX, COAST}
    files = {}
    if args.game_root:
        for relative in wanted:
            p = args.game_root / relative
            if p.is_file() and not p.is_symlink():
                need(p.stat().st_size <= 5_000_000, f"oversized preimage: {relative}")
                files[relative] = p.read_bytes()
        offline = [name for name in (TABLES, INDEX, MAP_PATHS[5011], MAP_PATHS[5016], MAP_PATHS[5115]) if name not in files]
        if offline:
            print("R08_NATIVE_PREFLIGHT_BLOCKED missing=" + ",".join(offline))
            return 2
        return 0 if audit(files, stamps) else 2
    package = mirror / "mapid-poco-20261213.tar.gz"
    need(package.stat().st_size <= 6_000_000 and digest(package.read_bytes()) == DELTA_HASH, "wrong mirror archive")
    with tarfile.open(package, "r:gz") as z:
        for item in z:
            if item.name in wanted:
                need(item.isfile() and item.size <= 5_000_000 and item.name not in files, "unexpected archive member")
                files[item.name] = z.extractfile(item).read()
    completed = audit(files, stamps)
    need(not completed, "expected sole delta, not full native installation")
    need(set(wanted) - set(files) == {MAP_PATHS[5114], MAP_PATHS[5025], MAP_PATHS[5045], COAST},
         "unexpected mirror scope")
    print("R08_MIRROR_ONLY_PASS (not a gameplay validation)")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, struct.error) as err:
        print(f"R08_STATIC_FAIL: {err}", file=sys.stderr)
        sys.exit(1)
