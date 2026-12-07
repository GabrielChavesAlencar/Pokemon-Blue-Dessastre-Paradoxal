"""Use the exact Kanto outdoor donors to compile and inspect the Vilá map source."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

# Reuse the previously tested archive identity verifier; this is not a K11 change.
from k11_seven_map_source_overlay import SOURCE_ARCHIVE, identity
from k11_chamber_draft import PINS, require, sha256
import kalos_opening_bundle as build
import kalos_pokemon_village as village
from kalos_opening_terrain import Terrain
from server.ruby_marshal import loads
from stage import serialize

archive, registry, out = map(Path, sys.argv[1:])
require(identity(archive) == SOURCE_ARCHIVE, "source archive does not match project pins")
pins = json.loads(PINS.read_text(encoding="utf-8"))["author_files"]
seven = shutil.which("7z")
require(seven is not None, "7-Zip missing")
identity_rows = json.loads(registry.read_text(encoding="utf-8"))["maps"]
require([(r["symbol"], r["id"]) for r in identity_rows if r["symbol"] == "VILA_POKEMON"] ==
        [("VILA_POKEMON", 5160)], "village reservation mismatch")

with TemporaryDirectory(prefix="kalos-wulfric-real-members-") as tmp:
    root = Path(tmp)
    for member in ("Data/Map005.rxdata", "Data/Tilesets.rxdata", "Graphics/Tilesets/Outside.png"):
        raw = subprocess.run([seven, "x", "-so", "-bd", "-spd", "--", str(archive),
                              f"Essentials FRLG/{member}"], capture_output=True, check=True, timeout=90).stdout
        require([len(raw), sha256(raw).hexdigest()] == pins[member], f"source member drift: {member}")
        path = root / member
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    # Only the Vilá map is compiled. The previous town stub is an inert
    # dictionary consumed by the author layout; no prior route/activity runs.
    layouts = village.layouts({"SNOWBELLE": Terrain(31, 25).layout()})
    name = "VILA_POKEMON"
    sheet = build.read_sheet(root, {"5": 5}, loads((root / "Data/Tilesets.rxdata").read_bytes()), layouts[name])
    obj, dry = build.native_map(layouts[name], sheet)
    ports = build.ports_for(name, layouts, dry)
    events = village.bind(obj, name, dry, ports, "Object sign")
    require(ports[0]["target"] == "R20" and ports[0]["standing"] == (33, 12) and ports[0]["trigger"] == (34, 12),
            "return to the woods changed")
    points = {(row["tile"][0], row["tile"][1]) for row in events}
    walk = dry - points - {(34, 12)}
    require((17, 10) in build.reachable((33, 12), walk), "no dry approach/exit before the dialogue")
    original = loads(serialize(obj, build.EVENT_CLASSES))
    npc = original.attrs["@events"][4701]
    event = [npc.attrs["@id"], npc.attrs["@name"].decode("ascii"), npc.attrs["@x"], npc.attrs["@y"]]
    require(event == [4701, "VILLAGE_WULFRIC", 17, 9] and
            [op.attrs["@parameters"] for op in npc.attrs["@pages"][0].attrs["@list"] if op.attrs["@code"] == 355]
            == [[b"BlueKalosPokemonVillage.meet_wulfric"]], "authored event instruction mismatched")
    out.write_text(json.dumps({"id": 5160, "event": event, "approach": [17, 10, 8]}), encoding="utf-8")
print("KALOS_WULFRIC_VILLAGE_REAL_MAP_SOURCE_OK outside_members=3 native_collision_route=out_and_back")
