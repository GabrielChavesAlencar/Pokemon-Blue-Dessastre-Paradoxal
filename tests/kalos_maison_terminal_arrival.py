"""Compile the actual Kiloude terminal with the source-authorized role-7 tiles."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from k11_seven_map_source_overlay import extract_verified_members
import kalos_opening_bundle as native
import kalos_kiloude_train as tmv
import kalos_maison_singles as maison
from server.ruby_marshal import loads
from stage import serialize

archive, pin, out = map(Path, sys.argv[1:])
registry = json.loads(pin.read_text(encoding="utf-8"))
assert [r["id"] for r in registry["maps"] if r["symbol"] == tmv.TERMINUS] == [5047]
layouts = tmv.layouts()
layouts.update(maison.layouts(layouts))
spec = layouts[tmv.TERMINUS]
with TemporaryDirectory(prefix="kalos-terminus-arrival-source-") as temp:
    root = Path(temp).resolve()
    extract_verified_members(archive.absolute(), root)
    sheet = native.read_sheet(root, {"7": 7}, loads((root / "Data/Tilesets.rxdata").read_bytes()), spec)
    obj, walkable = native.native_map(spec, sheet)
    ports = native.ports_for(tmv.TERMINUS, layouts, walkable)
    assert [(p["event"], p["target"], p["trigger"], p["standing"]) for p in ports] == [
        (1, tmv.STATION, (7, 2), (7, 3)), (2, tmv.CITY, (19, 16), (19, 15))
    ]
    actions = tmv.bind(obj, tmv.TERMINUS, walkable, ports, "Object sign")
    actions += maison.bind(obj, tmv.TERMINUS, walkable, ports, "Object sign")
    dry = walkable - {tuple(e["tile"]) for e in actions} - {(7, 2), (19, 16)}
    assert {(14, 11), (19, 15)} <= native.reachable((7, 3), dry)
    check = loads(serialize(obj, native.EVENT_CLASSES))
    desk = check.attrs["@events"][6401]
    assert [op.attrs["@parameters"] for op in desk.attrs["@pages"][0].attrs["@list"] if op.attrs["@code"] == 355] == [
        [b"BlueKalosMaisonSingles.confirm_arrival"]
    ]
    out.write_text(json.dumps([5047, desk.attrs["@id"], desk.attrs["@name"].decode("ascii"),
                               desk.attrs["@x"], desk.attrs["@y"]]), encoding="utf-8")
print("KALOS_KILOUDE_REAL_TERMINAL_OK dry=arrival_desk_plaza return_remains_symbolic")
