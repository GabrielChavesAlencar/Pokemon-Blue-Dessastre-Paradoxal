"""Round-trip the source-authored leader and make a compact fixture only."""
import json
from pathlib import Path
import sys
import kalos_prism_tower as tower
import kalos_opening_bundle as native
from kalos_opening_terrain import INDOOR, Terrain
from build_johto_events import EVENT_CLASSES, ruby
from server.ruby_marshal import loads
from stage import serialize

source, out = map(Path, sys.argv[1:])
reg = json.loads(source.read_text(encoding="utf-8"))["maps"]
arena_id, = [r["id"] for r in reg if r["symbol"] == "TORRE_PRISMA_ARENA"]
assert arena_id == 5153
place = "TORRE_PRISMA_ARENA"
layout = tower.layouts({"LUMIOSE_NORTE": Terrain(40, 30).layout()})[place]
ground = {(x,y) for y,row in enumerate(layout["local_tile_slots"]) for x,t in enumerate(row)
          if t == INDOOR["floor"]}
port = layout["links"]["TORRE_PRISMA_QUIZ"]
assert tuple(port["trigger"]) == (10, 16)
obj = ruby("RPG::Map", events={})
tower.bind(obj, place, ground, [port], "Object sign")
actor = loads(serialize(obj, EVENT_CLASSES)).attrs["@events"][2901]
assert (10, 5) in native.reachable((10, 15), ground - {(10, 4), (10, 16)})
assert [c.attrs["@parameters"] for c in actor.attrs["@pages"][0].attrs["@list"] if c.attrs["@code"] == 355] == [
    [b"BlueKalosPrismTower.clemont"]
]
out.write_text(json.dumps([arena_id, actor.attrs["@id"], actor.attrs["@name"].decode("ascii"),
                           actor.attrs["@x"], actor.attrs["@y"]]))
