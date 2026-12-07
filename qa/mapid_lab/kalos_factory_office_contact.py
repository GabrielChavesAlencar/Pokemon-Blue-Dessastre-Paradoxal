"""Pin and check authored Factory Office contact only; no installed gate state."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from difflib import unified_diff

from kalos_two_rewards_portability import get, layout_ports, need, reachable

PROJECT = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
SOURCE = "64d7e2ebd5a30543c1cdb532edbfbf099b583b9f"
CATALOG = "424a6226e14617e2dd89a07e9b03bf44ef75b9bf"
OFFICE = "FABRICA_POKEBOLAS_COMANDO"
FACTORY = "scripts/regions/KalosBallFactory.rb"
PINS = {
    "scripts/regions/audit.py": "8ab1eba3d043a4d9ffb471779578d7f9714ea67d",
    "scripts/regions/audit_johto.py": "5d9ed2b97a5ba88634bd092aa752e8ba5ec09eee",
    "scripts/regions/stage.py": "c2d77180f3bfaaaaff81e219297a7598aa2ec362",
    "scripts/regions/build_johto_events.py": "0f8665f023e1b4a92d7b2538466a98bb18cece9d",
    "scripts/regions/pbs.py": "1c2a325900129edc6356b7bc84d0dd7bdbebabec",
    "scripts/regions/kalos_opening_terrain.py": "50830f04159b12a58598610dec85eef1b2c1ba14",
    "scripts/regions/kalos_ball_factory.py": "fb3599324b6c078a03914bc734eb5674f9564584",
    FACTORY: "96b61f07285c6347b245eacf2978775aae4716c3",
    "scripts/regions/KalosLaverreGym.rb": "1265b63ff7359951def72b2bfa808f5916ae5a7e",
    "scripts/regions/KalosAutumnRoutes.rb": "1b5eb19e49e3fc6cce40c478278c84b0d277e7f5",
    "scripts/regions/KalosLostHotel.rb": "d4a98fda28b6788e6f001a7ddd19db6b333e6f9c",
    "server/ruby_marshal.py": "c514864b4fc2831fed1d0ec037d137ca7e45a976",
    "qa/mapid_lab/kalos_lab_candidate.json": "d226d569e872c33b6655b2b41bec30efa45ccd21",
}


def fetch(root):
    for path, sha in PINS.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        get((PROJECT, CATALOG if path.startswith("qa/") else SOURCE, path), target)
        raw = target.read_bytes()
        need(hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == sha, f"pin drift: {path}")


def witness(root):
    sys.path[:0] = [str(root/"scripts/regions"),str(root)]
    import kalos_ball_factory as builder
    import kalos_opening_terrain as terrain
    import build_johto_events as ev
    import stage
    import server.ruby_marshal as marshal
    need(all(Path(m.__file__).resolve().is_relative_to(root) for m in (builder, terrain, ev, stage, marshal)),
         "unexpected module origin")
    catalog = json.loads((root/"qa/mapid_lab/kalos_lab_candidate.json").read_text())
    row, = [entry for entry in catalog["maps"] if entry["symbol"] == OFFICE]
    district = terrain.Terrain(29,20).layout()  # disposable extraction boundary, not a map witness
    spec = builder.layouts({"LAVERRE_CENTRO": district})[OFFICE]
    cells = spec["local_tile_slots"]
    digest = hashlib.sha256(json.dumps(cells,separators=(",", ":")).encode()).hexdigest()
    need((row["id"],row["width"],row["height"],row["palette_role"],row["geometry_sha256"]) ==
         (5049,25,15,spec["kanto_map_role"],digest), "office geometry/id drift")
    floor = {(x,y) for y, line in enumerate(cells) for x, cell in enumerate(line)
             if tuple(cell) == terrain.INDOOR["floor"]}
    obj = ev.ruby("RPG::Map",events={})
    ports = layout_ports(spec)
    builder.bind(obj, OFFICE, floor, ports, "")
    events = marshal.loads(stage.serialize(obj.attrs["@events"],ev.EVENT_CLASSES))
    actor = events[3404].attrs
    page = actor["@pages"][0].attrs
    commands = [op.attrs for op in page["@list"]]
    need((actor["@id"],actor["@name"],actor["@x"],actor["@y"],page["@trigger"]) ==
         (3404,b"KALOS_FACTORY_PRESIDENCIA",12,4,0)
         and [c["@code"] for c in commands] == [355,0]
         and commands[0]["@parameters"] == [b"BlueKalosBallFactory.president"], "wrong event action")
    occupied = {(entry.attrs["@x"],entry.attrs["@y"]) for entry in events.values()}
    start = tuple(ports[0]["standing"])
    reachable_cells = reachable(start, floor - occupied)
    near = sorted(reachable_cells & {(12,5),(11,4),(13,4),(12,3)})
    need(near, "exact office terrain isolates the president")
    return [row["id"],actor["@id"],actor["@name"].decode(),actor["@x"],actor["@y"]], near


def candidate(orig):
    old = b"map && $game_map.equal?(map) && map.respond_to?(:events) &&"
    start = b"  def self.president_contact?(local, map, actor, player)"
    i = orig.index(start)
    tail = orig[i:]
    eol = b"\r\n" if b"\r\n" in orig else b"\n"
    refined = (b"map && $game_map.equal?(map) && map.respond_to?(:map_id) && map.map_id == 5049 &&"
               +eol+b"                        map.respond_to?(:events) &&")
    need(tail.count(old) == 1 and refined not in orig, "unexpected source bytes")
    updated = orig[:i] + tail.replace(old, refined, 1)
    need(updated.replace(refined, old, 1) == orig, "candidate not reversible")
    return updated


def run(out):
    with tempfile.TemporaryDirectory(prefix="kalos-factory-contact-") as p:
        root = Path(p)
        fetch(root)
        event, near = witness(root)
        original = (root/FACTORY).read_bytes()
        revised = candidate(original)
        patch_path = root/"KalosBallFactory.candidate.rb"
        patch_path.write_bytes(revised)
        runtime = root/"scripts/regions"
        support = [runtime/name for name in ("KalosLaverreGym.rb","KalosAutumnRoutes.rb","KalosLostHotel.rb")]
        harness = Path(__file__).with_suffix(".rb")
        for mode, source in (("original",root/FACTORY),("candidate",patch_path)):
            subprocess.run(["ruby","-c",str(source)],cwd=root,check=True,timeout=15)
            subprocess.run(["ruby",str(harness),mode,str(source),json.dumps(event),*map(str,support)],
                           cwd=root,check=True,timeout=15)
        if out:
            lines = unified_diff(original.decode().splitlines(keepends=True),revised.decode().splitlines(keepends=True),
                                 f"a/{FACTORY}", f"b/{FACTORY}",n=3)
            out.write_text("".join(lines),encoding="utf-8",newline="")
        print("KALOS_FACTORY_CONTACT_CANDIDATE_OK", event, f"role_floor_near={near}",
              "source_only=true ready_markers_written=0 transit=false unmatched_office_refused=true")


if __name__ == "__main__":
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
