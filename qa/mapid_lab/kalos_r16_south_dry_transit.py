"""Detached exact R16→South Hotel door/return graph; no runtime or ready markers."""
import ast
from collections import deque
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from kalos_two_rewards_portability import get, need

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
AUTHOR = "64d7e2ebd5a30543c1cdb532edbfbf099b583b9f"
CATALOG = "424a6226e14617e2dd89a07e9b03bf44ef75b9bf"
FILES = {
    "scripts/regions/audit.py": "8ab1eba3d043a4d9ffb471779578d7f9714ea67d",
    "scripts/regions/audit_johto.py": "5d9ed2b97a5ba88634bd092aa752e8ba5ec09eee",
    "scripts/regions/stage.py": "c2d77180f3bfaaaaff81e219297a7598aa2ec362",
    "scripts/regions/build_johto_events.py": "0f8665f023e1b4a92d7b2538466a98bb18cece9d",
    "scripts/regions/pbs.py": "1c2a325900129edc6356b7bc84d0dd7bdbebabec",
    "scripts/regions/kalos_opening_terrain.py": "50830f04159b12a58598610dec85eef1b2c1ba14",
    "scripts/regions/kalos_autumn_routes.py": "6e41fa5b1210ed20c62757383155d1811dc5281c",
    "scripts/regions/kalos_lost_hotel.py": "6b588664a8fa2f9d876f0fcdf8c4731111087525",
    "scripts/regions/kalos_opening_bundle.py": "89d2fc3876e7343925d0f502676122ecf57e8ff7",
    "scripts/regions/KalosLostHotel.rb": "d4a98fda28b6788e6f001a7ddd19db6b333e6f9c",
    "scripts/regions/KalosAutumnRoutes.rb": "1b5eb19e49e3fc6cce40c478278c84b0d277e7f5",
    "scripts/regions/KalosBallFactory.rb": "96b61f07285c6347b245eacf2978775aae4716c3",
    "scripts/regions/KalosLaverreGym.rb": "1265b63ff7359951def72b2bfa808f5916ae5a7e",
    "server/ruby_marshal.py": "c514864b4fc2831fed1d0ec037d137ca7e45a976",
    "qa/mapid_lab/kalos_lab_candidate.json": "d226d569e872c33b6655b2b41bec30efa45ccd21",
}
SOUTH = "LOST_HOTEL_SUL"


def fetch(root):
    for rel, sha in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        get((REPO, CATALOG if rel.startswith("qa/") else AUTHOR, rel), path)
        data = path.read_bytes()
        need(hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == sha, f"pin mismatch: {rel}")


def exact_port_tools(path):
    # Never import or run the full campaign builder. Compile only its two
    # pure position functions and their constant. No graphics or I/O.
    source = path.read_text()
    mod = ast.parse(source)
    selected = [n for n in mod.body if
        (isinstance(n, ast.FunctionDef) and n.name in {"ports_for", "reachable"}) or
        (isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
         and n.targets[0].id == "ARRIVAL_DIRECTION")]
    need(len(selected) == 3 and
         'if autumn_routes_mode and (source, target_area) in autumn_routes.GATED:' in source
         and 'hotel_condition = lost_hotel.GATES.get((source, target_area))' in source
         and 'lost_hotel.gate(page, hotel_condition[0])' in source, "assembler dispatch changed")
    ns = {"deque": deque}
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(path), "exec"), ns)
    return ns["ports_for"], ns["reachable"]


def role_cells(spec, *symbols):
    return {(x,y) for y,row in enumerate(spec["local_tile_slots"]) for x,cell in enumerate(row)
            if tuple(cell) in symbols}


def ops(event):
    return [x.attrs for x in event.attrs["@pages"][0].attrs["@list"]]


def check_runtime(root):
    path = root / "scripts/regions"
    names = ("KalosLaverreGym.rb", "KalosBallFactory.rb", "KalosAutumnRoutes.rb", "KalosLostHotel.rb")
    gym, factory, autumn, hotel = [(path/name).read_text() for name in names]
    for source, snippets in (
        (gym, ("def self.fairy_open?", "KALOS", "FAIRY")),
        (factory, ("BlueKalosLaverreGym.fairy_open?", 'local[PREFIX + "restored"] == true',
                   "def self.combat_complete?", "[:admin, :celosia, :bryony]")),
        (autumn, ("BlueKalosLaverreGym.fairy_open?", "BlueKalosBallFactory.factory_safe?")),
        (hotel, ('local["kalos_hotel_r16_boulder_moved"] == true',
                 'local["kalos_hotel_r16_boulder_moved"] = true', "BlueKalosAutumnRoutes.open?",
                 "BlueKalosCyllageField.route_open?", "native.strengthUsed",
                 "return false unless boulder_context?(*context, TARGET)", 'player.party.any?')),
    ):
        need(all(s in source for s in snippets), "a prerequisite disappeared")
    script = """
ARGV.each { |file| require File.expand_path(file) }
abort "unexpected ready file" if BlueKalosLaverreGym.ready? || BlueKalosBallFactory.ready? ||
  BlueKalosAutumnRoutes.ready? || BlueKalosLostHotel.ready?
abort "opened in detached environment" if BlueKalosBallFactory.factory_safe? ||
  BlueKalosAutumnRoutes.open? || BlueKalosLostHotel.hotel_open? || BlueKalosLostHotel.south_open?
abort "out of scope" if defined?(BlueKalosRoute12Surf)
"""
    subprocess.run(["ruby","--disable-gems","-e",script,*[str(path/n) for n in names]],
                   cwd=root, check=True, timeout=15)


def prove(root):
    path = root / "scripts/regions"
    sys.path[:0] = [str(path), str(root)]
    import kalos_opening_terrain as t
    import kalos_autumn_routes as a
    import kalos_lost_hotel as h
    import build_johto_events as e
    import stage
    import server.ruby_marshal as m
    need(all(Path(x.__file__).resolve().is_relative_to(root) for x in (t,a,h,e,stage,m)), "source alias")
    ports_for, bfs = exact_port_tools(path/"kalos_opening_bundle.py")
    catalog = {r["symbol"]:r for r in json.loads((root/"qa/mapid_lab/kalos_lab_candidate.json").read_text())["maps"]}
    # The plaza is scratch only, needed by autumn.layouts to generate its
    # actual authored R15/R16. Those genuine inputs feed Hotel without an aggregate.
    plaza = t.Terrain(35,21).layout()
    layouts = {"LAVERRE_CENTRO": plaza, **a.layouts({"LAVERRE_CENTRO": plaza})}
    layouts.update(h.layouts(layouts))
    ids = {k:catalog[k]["id"] for k in ("R15","R16",SOUTH)}
    need(ids == {"R15":5124,"R16":5125,SOUTH:5095}, "regional ID changed")
    for name in ("R16", SOUTH):
        spec, entry = layouts[name],catalog[name]
        rows = spec["local_tile_slots"]
        need((len(rows[0]), len(rows), spec["kanto_map_role"], hashlib.sha256(
              json.dumps(rows,separators=(",",":")).encode()).hexdigest()) ==
             (entry["width"],entry["height"],entry["palette_role"],entry["geometry_sha256"]),
             f"geometry does not match approved {name}")
    roles = {"R16":role_cells(layouts["R16"],t.OUTDOOR["path"],t.OUTDOOR["ground"]),
             SOUTH:role_cells(layouts[SOUTH],t.INDOOR["floor"])}
    ports = {key:ports_for(key,layouts,roles[key]) for key in roles}
    result = {}
    for key in roles:
        obj = e.ruby("RPG::Map",events={})
        events = obj.attrs["@events"]
        for port in ports[key]:
            target = port["target"]
            page = e.event_page(warp=(ids[target],*port["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4] = port["arrival_direction"]
            if (key,target) in a.GATED:
                a.gate(page)
            requirement = h.GATES.get((key,target))
            if requirement:
                h.gate(page,requirement[0])
            x,y = port["trigger"]
            events[port["event"]] = e.ruby("RPG::Event",id=port["event"],name=f"Kalos Portal {target}".encode(),
                                           x=x,y=y,pages=[page])
        if key == "R16":
            a.bind(obj,key,roles[key],ports[key],"")
        h.bind(obj,key,roles[key],ports[key],"","QA_PLACEHOLDER_NOT_A_DEPLOYED_ASSET")
        result[key] = m.loads(stage.serialize(events,e.EVENT_CLASSES))
    r16, south = result["R16"], result[SOUTH]
    forward, back = ops(r16[2]), ops(south[1])
    need([r["@code"] for r in forward] == [111,201,0,411,355,0,412,0] and
         forward[0]["@parameters"] == [12,b"BlueKalosLostHotel.south_open?"] and
         forward[1]["@indent"] == 1 and forward[1]["@parameters"] == [0,5095,11,15,8,0] and
         forward[4]["@parameters"] == [b"BlueKalosLostHotel.south_blocked"], "changed guarded entry")
    need([r["@code"] for r in back] == [201,0] and back[0]["@indent"] == 0 and
         back[0]["@parameters"] == [0,5125,24,9,2,0], "return incorrectly gated or aimed")
    need([r["@code"] for r in ops(r16[1])] == [201,0] and
         ops(r16[1])[0]["@parameters"] == [0,5124,25,25,8,0] and
         {p["target"] for p in ports["R16"]} == {"R15",SOUTH} and
         [p["target"] for p in ports[SOUTH]] == ["R16"], "return or wings topology changed")
    point = lambda event: (event.attrs["@x"],event.attrs["@y"])
    need((point(r16[2]),point(south[1])) == ((24,8),(11,16)) and
         all(x.attrs["@pages"][0].attrs["@trigger"] == 1 for x in (r16[2],south[1])),
         "wrong trigger tile or mode")
    boulder = r16[3601]
    need(point(boulder) == (25,10) and boulder.attrs["@name"] == b"HOTEL_R16_BOULDER" and
         boulder.attrs["@pages"][0].attrs["@trigger"] == 0 and
         ops(boulder)[0]["@parameters"] == [h.BOULDER_SCRIPT.encode()], "wrong original boulder Action")
    blocked = {point(e) for i,e in r16.items() if i != 3601}
    scores = []
    for ball in ((25,10),(25,9)):
        cells = roles["R16"] - blocked - {ball}
        need((24,9) in cells and (20,1) in cells, "return arrived on occupied tile")
        reachable = bfs((20,1),cells)
        need({(25,11),(24,9)} <= reachable and (25,9) in roles["R16"]
             and (24,8) not in reachable, "approach or bypass lost without entering the stair event")
        scores.append(len(reachable))
    need((11,15) in roles[SOUTH] and (11,15) not in {point(e) for e in south.values()},
         "arrival on event/obstacle in Hotel")
    check_runtime(root)
    print("KALOS_R16_DRY_SOUTH_SOURCE_OK ids=5125,5095,5124 role_cells_before_after=" + str(scores),
          "enter=guarded exit=unconditional outside_return=unconditional no_marker_no_unlock_no_native")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="kalos-r16-dry-transit-") as temp:
        root = Path(temp)
        fetch(root)
        prove(root)
