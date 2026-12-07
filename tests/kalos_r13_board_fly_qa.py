"""Round-trip the authored R13 board page; do not produce or mount an R12 map."""
import json
from pathlib import Path
import sys

import kalos_route13_fly as authored
from build_johto_events import EVENT_CLASSES, ruby
from kalos_opening_terrain import OUTDOOR, Terrain
from server.ruby_marshal import loads
from stage import serialize

reg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
out = Path(sys.argv[2])
ids = {r["symbol"]: r["id"] for r in reg["maps"] if r["symbol"] in authored.ACTIONS}
assert ids == {"COUMARINE_ALTA": 5037, "R13_NORTE": 5121, "SHALOUR": 5140}
# Only R13 is produced. The prerequisite Coumarine layout is a disposable carrier
# for the source builder's existing position and does not assert city readiness.
scene = authored.layouts({"COUMARINE_ALTA": Terrain(35, 24).layout()})["R13_NORTE"]
walk = {(x,y) for y,row in enumerate(scene["local_tile_slots"]) for x,tile in enumerate(row)
        if tile == OUTDOOR["path"]}
obj = ruby("RPG::Map", events={})
events = authored.bind(obj, "R13_NORTE", walk, [{"trigger": [13, 0], "standing": [13, 1]}],
                       "Object sign", ids)
rec = loads(serialize(obj, EVENT_CLASSES)).attrs["@events"][2201]
cmd = rec.attrs["@pages"][0].attrs["@list"][0]
assert cmd.attrs["@code"] == 355 and cmd.attrs["@parameters"] == [b"BlueKalosRoute13Fly.board(5121)"]
assert events[0]["tile"] == (12, 5)
out.write_text(json.dumps([ids["R13_NORTE"],rec.attrs["@id"],rec.attrs["@name"].decode("ascii"),
                           rec.attrs["@x"],rec.attrs["@y"]]), encoding="utf-8")
