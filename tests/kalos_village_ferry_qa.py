"""Verify the existing native ferry page with real dry tiles and authored water mask."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import kalos_opening_bundle as build
import kalos_pokemon_village as village
import kalos_unknown_dungeon as dungeon
from kalos_opening_terrain import Terrain
from server.ruby_marshal import loads
from stage import serialize

archive, reg, out = map(Path, sys.argv[1:])
pins = json.loads(Path("qa/kalos_fossil_windows/windows_sources.json").read_text(encoding="utf-8"))
assert archive.stat().st_size == pins["frlg_archive"]["size"]
with archive.open("rb") as file:
    h = sha256()
    for chunk in iter(lambda: file.read(1 << 20), b""):
        h.update(chunk)
assert h.hexdigest() == pins["frlg_archive"]["sha256"]
ids = {row["symbol"]: row["id"] for row in json.loads(reg.read_text(encoding="utf-8"))["maps"]}
assert ids[dungeon.VILLAGE] == 5160
layouts = village.layouts({"SNOWBELLE": Terrain(35,25).layout()})
layouts.update(dungeon.layouts(layouts))
spec = layouts[dungeon.VILLAGE]
with TemporaryDirectory(prefix="kalos-ferry-dry-proof-") as folder:
    root = Path(folder)
    seven = shutil.which("7z")
    for path in ("Data/Map005.rxdata", "Data/Tilesets.rxdata", "Graphics/Tilesets/Outside.png"):
        payload = subprocess.run([seven, "x", "-so", "-bd", "-spd", "--", str(archive), f"Essentials FRLG/{path}"],
                                 check=True, capture_output=True, timeout=60).stdout
        assert [len(payload), sha256(payload).hexdigest()] == pins["author_files"][path]
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    sheet = build.read_sheet(root, {"5": 5}, loads((root / "Data/Tilesets.rxdata").read_bytes()), spec)
    obj, all_before_pond = build.native_map(spec, sheet)
    water = village.water_cells(dungeon.VILLAGE)
    dry = all_before_pond - water
    ports = build.ports_for(dungeon.VILLAGE, layouts, dry, surf_tiles=water)
    villagers = village.bind(obj, dungeon.VILLAGE, dry, ports, "Object sign")
    # Use the exact source builder. It rejects landing off the east dry side,
    # needing water after landing, and crossing between the dry components.
    reports = dungeon.bind(obj, dungeon.VILLAGE, dry, ports, "Object sign", ids, build.reachable)
    assert reports == [{"event": 6101, "tile": (3,12), "name": "KALOS_UNKNOWN_FERRY_BACK", "dry_return": (12,13)}]
    decoded = loads(serialize(obj, build.EVENT_CLASSES))
    ferry = decoded.attrs["@events"][6101]
    commands = ferry.attrs["@pages"][0].attrs["@list"]
    args = commands[1].attrs["@parameters"]
    assert args == [0, 5160, 12, 13, 2, 0]
    stand = (3,11)
    without_events = dry - {(3,12)} - {tuple(v["tile"]) for v in villagers} - {p["trigger"] for p in ports}
    assert (2,6) in build.reachable(stand, without_events) and (33,12) in build.reachable((12,13), without_events)
    def json_param(p):
        return p.decode("ascii") if isinstance(p, bytes) else p
    out.write_text(json.dumps({
        "map": 5160,"id": ferry.attrs["@id"],"name": ferry.attrs["@name"].decode("ascii"),
        "location": [ferry.attrs["@x"], ferry.attrs["@y"]], "standing": stand,
        "commands": [[c.attrs["@code"], c.attrs["@indent"], list(map(json_param,c.attrs["@parameters"]))]
                     for c in commands],
    }), encoding="utf-8")
print("KALOS_VILLAGE_FERRY_DRY_SAME_MAP_PROOF west_cave_to_ferry east_landing_to_R20")
